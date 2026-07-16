"""
Event Bus (Redis Pub/Sub)
---------------------------
Decouples agents from the WebSocket layer. Agents publish typed events;
app/websocket/manager.py subscribes and fans them out to connected clients.
This means Sentinel/Oracle/Strategist never need to know a WebSocket exists.
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, AsyncIterator

from app.core.redis_client import redis_client


class EventBus:
    def __init__(self, redis_conn=redis_client):
        self._redis = redis_conn

    async def publish(self, channel: str, event_type: str, data: dict[str, Any]) -> None:
        message = json.dumps(
            {
                "event_type": event_type,
                "timestamp": datetime.utcnow().isoformat(),
                "data": data,
            },
            default=str,
        )
        await self._redis.publish(channel, message)

    async def subscribe(self, *channels: str) -> AsyncIterator[dict]:
        pubsub = self._redis.pubsub()
        await pubsub.subscribe(*channels)
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            yield json.loads(message["data"])

    async def close(self) -> None:
        await self._redis.close()


event_bus = EventBus()
