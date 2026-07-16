"""
Thin wrapper around scikit-learn's IsolationForest that:
  - reads/writes its baseline history through BaselineStore (Redis), so the
    behavioral memory itself is durable and shared across every API worker
  - keeps a small per-process cache of the *fitted model* as a performance
    optimization only -- unlike the baseline data, a fitted model is a
    derived artifact, so it's safe for each worker to hold its own copy
    without affecting correctness (every worker refits from the same
    shared history and converges to equivalent decisions)
  - runs the actual fit/score (CPU-bound, scikit-learn is synchronous) in a
    thread via asyncio.to_thread so a slow fit never blocks the event loop
  - handles cold start gracefully (no baseline yet -> low, honest confidence)
  - reports which features contributed most, for explainability
"""
from __future__ import annotations

import asyncio

import numpy as np
from sklearn.ensemble import IsolationForest

from app.core.config import settings
from app.services.baseline import FEATURE_ORDER
from app.services.baseline_store import BaselineStore

MIN_SAMPLES_TO_FIT = 20


class AnomalyDetector:
    def __init__(self, store: BaselineStore | None = None) -> None:
        self._store = store or BaselineStore()
        # entity_key -> (history_length_when_fit, fitted_model)
        self._model_cache: dict[str, tuple[int, IsolationForest]] = {}

    async def score(self, entity_key: str, features: dict[str, float]) -> tuple[float, list[str]]:
        await self._store.append(entity_key, features)
        history = await self._store.history(entity_key)

        if len(history) < MIN_SAMPLES_TO_FIT:
            # Cold start: not enough shared baseline history to trust a model yet.
            return 0.05, []

        X = np.array(history)
        vector = X[-1]  # the sample we just appended

        cached = self._model_cache.get(entity_key)
        if cached and cached[0] == len(history):
            model = cached[1]
        else:
            model = await asyncio.to_thread(self._fit, X)
            self._model_cache[entity_key] = (len(history), model)

        raw_score = await asyncio.to_thread(self._score_sample, model, vector)
        normalized_score = float(np.clip(raw_score, 0, 1))

        contributing = self._top_contributing_features(vector, X)
        return normalized_score, contributing

    @staticmethod
    def _fit(X: np.ndarray) -> IsolationForest:
        model = IsolationForest(
            contamination=settings.ISOLATION_FOREST_CONTAMINATION,
            random_state=42,
            n_estimators=100,
        )
        model.fit(X)
        return model

    @staticmethod
    def _score_sample(model: IsolationForest, vector: np.ndarray) -> float:
        return float(-model.score_samples(vector.reshape(1, -1))[0])

    @staticmethod
    def _top_contributing_features(sample: np.ndarray, history: np.ndarray, top_n: int = 2) -> list[str]:
        means = history.mean(axis=0)
        stds = history.std(axis=0) + 1e-6
        z_scores = np.abs((sample - means) / stds)
        top_indices = np.argsort(z_scores)[::-1][:top_n]
        return [FEATURE_ORDER[i] for i in top_indices if z_scores[i] > 1.0]
