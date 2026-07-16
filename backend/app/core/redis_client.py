"""
Single shared async Redis connection. Every component that talks to Redis —
the agent event bus (agents/core/bus.py) and Oracle's behavioral baseline
store (services/baseline_store.py) — pulls from here instead of opening its
own connection, mirroring the one-client-per-external-service pattern
already used for Postgres (database/session.py), Neo4j (graph/neo4j_client.py),
and Qdrant (rag/service.py).
"""
from __future__ import annotations

import redis.asyncio as redis

from app.core.config import settings

redis_client: redis.Redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
