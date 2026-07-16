import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Severity, ThreatStatus, ActionStatus, ActionType


class MitreMappingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    technique_id: str
    match_confidence: float = Field(ge=0, le=1)
    rationale: Optional[str] = None


class RecommendedActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    action_type: ActionType
    status: ActionStatus
    rationale: str
    target: dict
    priority: int
    requires_approval: bool


class ThreatOut(BaseModel):
    """
    The canonical threat contract returned to the frontend.
    Every field here is required by design — the UI cards assume it exists.
    """
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    summary: str
    severity: Severity
    status: ThreatStatus
    confidence: float = Field(ge=0, le=1)
    risk_score: float = Field(ge=0, le=100)
    host_id: Optional[uuid.UUID] = None
    identity_id: Optional[uuid.UUID] = None
    predicted_next_steps: list[dict] = Field(default_factory=list)
    mitre_mappings: list[MitreMappingOut] = Field(default_factory=list)
    recommended_actions: list[RecommendedActionOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ThreatListParams(BaseModel):
    severity: Optional[Severity] = None
    status: Optional[ThreatStatus] = None
    host_id: Optional[uuid.UUID] = None
    limit: int = 50
    offset: int = 0


class ActionDecision(BaseModel):
    approve: bool
    approved_by: str
    note: Optional[str] = None
