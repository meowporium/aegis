from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket.manager import connection_manager

router = APIRouter()


@router.websocket("/live")
async def live_feed(websocket: WebSocket):
    """
    Single WebSocket endpoint for the entire SOC command center UI.
    Every message is JSON: {"event_type": str, "timestamp": iso8601, "data": {...}}

    event_type values (see app/core/config.py channel names + agents/*):
      - event.ingested        (Sentinel)   -> Threat Feed live ticker
      - anomaly.detected      (Oracle)     -> Threat Feed + Host Explorer risk bump
      - threat.created        (Strategist) -> Dashboard, Threat Timeline, Attack Graph
      - agent.status          (all agents) -> Commander chat "agents online" indicator
    """
    await connection_manager.connect(websocket)
    try:
        while True:
            # Currently server-push only; keep the socket alive and ignore client pings.
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
