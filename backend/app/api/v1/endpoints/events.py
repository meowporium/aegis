from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.event import EventIn
from app.services.threat_service import process_event_and_persist

router = APIRouter()


@router.post("", status_code=202)
async def ingest_event(
    event: EventIn,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Accepts one raw telemetry record and runs it through the full detection
    pipeline (Sentinel -> Oracle -> Athena -> Strategist -> Commander)
    asynchronously. Returns immediately; results stream over the WebSocket
    and land in /api/v1/threats once persisted.
    """
    raw_event = event.model_dump(mode="json")
    background_tasks.add_task(_run_pipeline_safely, raw_event)
    return {"accepted": True, "message": "Event queued for AEGIS pipeline processing"}


async def _run_pipeline_safely(raw_event: dict) -> None:
    from app.database.session import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        try:
            await process_event_and_persist(db, raw_event)
        except Exception as exc:  # noqa: BLE001
            from loguru import logger

            logger.exception(f"Pipeline run failed for event: {exc}")
