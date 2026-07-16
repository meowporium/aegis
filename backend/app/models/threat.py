import uuid
from typing import Optional

from sqlalchemy import String, Float, ForeignKey, JSON, Enum as SAEnum, ARRAY
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import UUIDPrimaryKeyMixin, TimestampMixin
from app.models.enums import Severity, ThreatStatus, ActionStatus, ActionType


class Threat(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    A Strategist-synthesized threat: one or more anomalies interpreted as
    (likely) attacker behavior, with attributed intent and predicted next steps.

    CONTRACT: every Threat surfaced to the UI must carry confidence, evidence,
    a MITRE mapping, and at least one recommended action. This is enforced at
    the service layer (see services/threat_service.py), not just by convention.
    """
    __tablename__ = "threats"

    title: Mapped[str] = mapped_column(String(255))
    summary: Mapped[str] = mapped_column(String(4000))  # Commander's natural-language explanation
    severity: Mapped[Severity] = mapped_column(SAEnum(Severity), index=True)
    status: Mapped[ThreatStatus] = mapped_column(SAEnum(ThreatStatus), default=ThreatStatus.NEW, index=True)

    confidence: Mapped[float] = mapped_column(Float)  # 0-1, Strategist's calibrated confidence
    risk_score: Mapped[float] = mapped_column(Float)  # 0-100 composite, drives dashboard sort order

    host_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("hosts.id"), nullable=True)
    identity_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identities.id"), nullable=True
    )

    anomaly_ids: Mapped[list] = mapped_column(ARRAY(UUID(as_uuid=True)), default=list)  # evidence trail
    predicted_next_steps: Mapped[list] = mapped_column(JSON, default=list)  # Strategist's forecast, ordered
    attack_graph_node_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)  # Neo4j node ref

    mitre_mappings: Mapped[list["ThreatMitreMapping"]] = relationship(
        back_populates="threat", cascade="all, delete-orphan"
    )
    recommended_actions: Mapped[list["RecommendedAction"]] = relationship(
        back_populates="threat", cascade="all, delete-orphan"
    )


class MitreTechnique(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Local cache of ATT&CK techniques, kept in sync from Athena's RAG corpus."""
    __tablename__ = "mitre_techniques"

    technique_id: Mapped[str] = mapped_column(String(16), unique=True, index=True)  # e.g. "T1059.001"
    name: Mapped[str] = mapped_column(String(255))
    tactic: Mapped[str] = mapped_column(String(128), index=True)  # e.g. "Execution"
    description: Mapped[str] = mapped_column(String(4000))
    url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)


class ThreatMitreMapping(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Join table: which ATT&CK techniques explain this threat, and how confidently."""
    __tablename__ = "threat_mitre_mappings"

    threat_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("threats.id"))
    technique_id: Mapped[str] = mapped_column(String(16), ForeignKey("mitre_techniques.technique_id"))
    match_confidence: Mapped[float] = mapped_column(Float)  # Athena's RAG similarity/relevance score
    rationale: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)  # why this technique fits

    threat: Mapped["Threat"] = relationship(back_populates="mitre_mappings")
    technique: Mapped["MitreTechnique"] = relationship()


class RecommendedAction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Commander's recommended containment action for a threat. Vulcan (future agent)
    executes these via SOAR playbooks once approved; today they require human approval.
    """
    __tablename__ = "recommended_actions"

    threat_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("threats.id"))
    action_type: Mapped[ActionType] = mapped_column(SAEnum(ActionType))
    status: Mapped[ActionStatus] = mapped_column(SAEnum(ActionStatus), default=ActionStatus.RECOMMENDED)
    rationale: Mapped[str] = mapped_column(String(2000))  # WHY this action, in plain language
    target: Mapped[dict] = mapped_column(JSON)  # e.g. {"host_id": "...", "process_pid": 4821}
    priority: Mapped[int] = mapped_column(Float, default=3)  # 1 (urgent) - 5 (low)
    requires_approval: Mapped[bool] = mapped_column(default=True)
    approved_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    executed_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    threat: Mapped["Threat"] = relationship(back_populates="recommended_actions")
