from fastapi import APIRouter

from app.api.v1.endpoints import agents, chat, events, hosts, threats

api_router = APIRouter()

api_router.include_router(events.router, prefix="/events", tags=["events"])
api_router.include_router(threats.router, prefix="/threats", tags=["threats"])
api_router.include_router(hosts.router, prefix="/hosts", tags=["hosts"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(chat.router, prefix="/chat", tags=["commander-chat"])
