import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EventSource


class EventIn(BaseModel):
    """What Sentinel accepts from a log source / collector agent."""
    occurred_at: datetime
    source: EventSource
    event_type: str
    hostname: Optional[str] = None
    username: Optional[str] = None
    raw_payload: dict = Field(default_factory=dict)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    occurred_at: datetime
    source: EventSource
    event_type: str
    host_id: Optional[uuid.UUID] = None
    identity_id: Optional[uuid.UUID] = None
    normalized: dict
    created_at: datetime


class AnomalyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_id: Optional[uuid.UUID]
    host_id: Optional[uuid.UUID]
    identity_id: Optional[uuid.UUID]
    anomaly_score: float = Field(ge=0, le=1)
    detector: str
    explanation: Optional[str] = None
    created_at: datetime
