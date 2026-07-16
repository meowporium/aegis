"""
Connection manager for the live SOC feed. Bridges the Redis event bus
(agents/core/bus.py) to browser WebSocket clients.

One background listener task per channel forwards messages to every
connected client. This is the only place that knows about WebSockets —
agents remain completely unaware the frontend exists.
"""
from __future__ import annotations

import asyncio
import json

from fastapi import WebSocket
from loguru import logger

from app.agents.core.bus import event_bus
from app.core.config import settings

ALL_CHANNELS = [
    settings.CHANNEL_RAW_EVENTS,
    settings.CHANNEL_ANOMALIES,
    settings.CHANNEL_THREATS,
    settings.CHANNEL_AGENT_STATUS,
]


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._listener_task: asyncio.Task | None = None

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.add(websocket)
        logger.info(f"WS client connected. Active: {len(self._connections)}")
        if self._listener_task is None:
            self._listener_task = asyncio.create_task(self._listen_to_redis())

    def disconnect(self, websocket: WebSocket) -> None:
        self._connections.discard(websocket)
        logger.info(f"WS client disconnected. Active: {len(self._connections)}")

    async def broadcast(self, message: dict) -> None:
        dead: list[WebSocket] = []
        for connection in self._connections:
            try:
                await connection.send_text(json.dumps(message, default=str))
            except Exception:  # noqa: BLE001
                dead.append(connection)
        for d in dead:
            self.disconnect(d)

    async def _listen_to_redis(self) -> None:
        logger.info(f"WS manager subscribing to channels: {ALL_CHANNELS}")
        async for message in event_bus.subscribe(*ALL_CHANNELS):
            await self.broadcast(message)


connection_manager = ConnectionManager()
