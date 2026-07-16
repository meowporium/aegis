import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.models.entities import Host

router = APIRouter()


@router.get("")
async def list_hosts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Host).order_by(Host.risk_score.desc()))
    return result.scalars().all()


@router.get("/{host_id}")
async def get_host(host_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    host = await db.get(Host, host_id)
    if not host:
        raise HTTPException(status_code=404, detail="Host not found")
    return host
