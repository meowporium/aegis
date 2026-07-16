import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database.session import get_db
from app.models.enums import ActionStatus, ThreatStatus
from app.models.threat import RecommendedAction, Threat
from app.schemas.threat import ActionDecision, ThreatOut

router = APIRouter()


@router.get("", response_model=list[ThreatOut])
async def list_threats(
    severity: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(Threat)
        .options(selectinload(Threat.mitre_mappings), selectinload(Threat.recommended_actions))
        .order_by(Threat.risk_score.desc(), Threat.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if severity:
        query = query.where(Threat.severity == severity)
    if status:
        query = query.where(Threat.status == status)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{threat_id}", response_model=ThreatOut)
async def get_threat(threat_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    query = (
        select(Threat)
        .options(selectinload(Threat.mitre_mappings), selectinload(Threat.recommended_actions))
        .where(Threat.id == threat_id)
    )
    result = await db.execute(query)
    threat = result.scalar_one_or_none()
    if not threat:
        raise HTTPException(status_code=404, detail="Threat not found")
    return threat


@router.patch("/{threat_id}/status", response_model=ThreatOut)
async def update_threat_status(threat_id: uuid.UUID, new_status: ThreatStatus, db: AsyncSession = Depends(get_db)):
    threat = await db.get(Threat, threat_id)
    if not threat:
        raise HTTPException(status_code=404, detail="Threat not found")
    threat.status = new_status
    await db.commit()
    await db.refresh(threat)
    return threat


@router.post("/actions/{action_id}/decision")
async def decide_action(action_id: uuid.UUID, decision: ActionDecision, db: AsyncSession = Depends(get_db)):
    """
    Human-in-the-loop approval gate for RecommendedAction. Until Vulcan is
    live, approval only updates status — it does not trigger execution.
    """
    action = await db.get(RecommendedAction, action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Recommended action not found")

    action.status = ActionStatus.APPROVED if decision.approve else ActionStatus.REJECTED
    action.approved_by = decision.approved_by
    await db.commit()
    await db.refresh(action)
    return {
        "action_id": str(action.id),
        "status": action.status,
        "note": "Vulcan execution agent is not yet active; this action awaits manual execution.",
    }
