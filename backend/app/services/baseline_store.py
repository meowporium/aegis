"""
Redis-backed rolling feature-vector history per entity (host or identity).

This is the durable, shared state Oracle's Isolation Forest scores against.
Moving it out of process memory (a plain deque) into Redis means:
  - restarting the API doesn't erase behavioral memory for every host/user
  - running multiple API workers doesn't give each worker its own
    disagreeing idea of what's "normal" for the same entity

Storage: one Redis List per entity (key: aegis:baseline:{entity_key}),
capped to `window_size` via LTRIM immediately after each RPUSH — oldest
samples fall off automatically, the same sliding-window semantics as the
deque(maxlen=...) this replaces.
"""
from __future__ import annotations

import json

from app.core.redis_client import redis_client
from app.services.baseline import FEATURE_ORDER, WINDOW_SIZE


class BaselineStore:
    def __init__(self, window_size: int = WINDOW_SIZE, redis_conn=redis_client) -> None:
        self._redis = redis_conn
        self._window_size = window_size

    @staticmethod
    def _key(entity_key: str) -> str:
        return f"aegis:baseline:{entity_key}"

    async def append(self, entity_key: str, features: dict[str, float]) -> None:
        vector = [features.get(f, 0.0) for f in FEATURE_ORDER]
        key = self._key(entity_key)
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.rpush(key, json.dumps(vector))
            pipe.ltrim(key, -self._window_size, -1)
            await pipe.execute()

    async def history(self, entity_key: str) -> list[list[float]]:
        raw = await self._redis.lrange(self._key(entity_key), 0, -1)
        return [json.loads(r) for r in raw]

    async def clear(self, entity_key: str) -> None:
        """Reset an entity's baseline. Mainly useful for tests and for
        deliberately re-baselining a host after a known-good reimage."""
        await self._redis.delete(self._key(entity_key))
