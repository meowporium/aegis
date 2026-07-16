from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.agents.core.bus import event_bus
from app.api.v1.router import api_router
from app.core.config import settings
from app.database.session import Base, engine
from app.graph.neo4j_client import neo4j_client
from app.websocket.routes import router as websocket_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} ({settings.APP_ENV})")
    # Foundation scope: create tables directly. Switch to `alembic upgrade head`
    # exclusively once migrations are the source of truth in every environment.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    logger.info("Shutting down AEGIS backend")
    await engine.dispose()
    await neo4j_client.close()
    await event_bus.close()


app = FastAPI(
    title="AEGIS — Artificial Executive Guardian Intelligence System",
    description="Autonomous AI cyber-defense commander: detection, prediction, explanation, containment.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.include_router(websocket_router, prefix="/ws", tags=["websocket"])


@app.get("/health")
async def health():
    return {"status": "operational", "service": settings.APP_NAME}
