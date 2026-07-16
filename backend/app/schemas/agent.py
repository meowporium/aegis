import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.enums import AgentName


class AgentStatusOut(BaseModel):
    agent: AgentName
    status: str  # idle / running / success / error
    last_run_at: Optional[datetime] = None
    last_duration_ms: Optional[float] = None
    detail: Optional[str] = None


class ChatMessageIn(BaseModel):
    conversation_id: Optional[uuid.UUID] = None
    message: str
    threat_id: Optional[uuid.UUID] = None  # optional: ask Commander about a specific threat


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    citations: list[dict]
    created_at: datetime
