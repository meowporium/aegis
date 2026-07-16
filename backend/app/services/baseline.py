"""
Turns a normalized event into a numeric feature vector Oracle can score.

Foundation scope: a small, interpretable set of features so anomaly
explanations stay human-readable. Extend as real telemetry sources are wired
in (process ancestry depth, rare parent/child pairs, off-hours access,
impossible-travel geo deltas, data volume z-scores, etc).

FEATURE_ORDER is the single source of truth for the baseline's feature
schema -- both the Redis-backed store (baseline_store.py) and the scorer
(anomaly_detector.py) import it from here so the vector ordering can never
drift between what's written and what's read.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

FEATURE_ORDER = ["hour_of_day", "is_off_hours", "event_type_rarity", "payload_size"]

# How many samples a rolling baseline needs before Oracle trusts it enough
# to score against, and how many samples the sliding window retains.
MIN_SAMPLES_TO_FIT = 20
WINDOW_SIZE = 500


def build_feature_vector(normalized_event: dict[str, Any]) -> dict[str, float]:
    occurred_at = normalized_event.get("occurred_at")
    hour = 12.0
    if isinstance(occurred_at, str):
        try:
            hour = datetime.fromisoformat(occurred_at.replace("Z", "+00:00")).hour
        except ValueError:
            pass

    event_type = normalized_event.get("event_type", "unknown")

    return {
        "hour_of_day": float(hour),
        "is_off_hours": 1.0 if hour < 6 or hour > 20 else 0.0,
        "event_type_rarity": _event_type_rarity(event_type),
        "payload_size": float(len(str(normalized_event.get("raw_payload", {})))),
    }


# Placeholder rarity table — in production this is computed from rolling
# frequency counts per entity, stored in Redis with a sliding TTL window.
_KNOWN_RARE_TYPES = {"process_create_from_office_doc", "lsass_access", "new_admin_account"}


def _event_type_rarity(event_type: str) -> float:
    return 1.0 if event_type in _KNOWN_RARE_TYPES else 0.1
