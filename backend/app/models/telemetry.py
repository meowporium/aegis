import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Float, ForeignKey, DateTime, JSON, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import UUIDPrimaryKeyMixin, TimestampMixin
from app.models.enums import EventSource


class Event(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    A single normalized security telemetry record, produced by Sentinel
    after parsing raw logs (EDR, firewall, auth, DNS, cloud trail, netflow...).
    This is the atomic unit everything else (anomalies, threats) derives from.
    """
    __tablename__ = "events"

    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    source: Mapped[EventSource] = mapped_column(SAEnum(EventSource), index=True)
    event_type: Mapped[str] = mapped_column(String(128), index=True)  # e.g. "process_create", "login", "dns_query"

    host_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hosts.id"), nullable=True, index=True
    )
    identity_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identities.id"), nullable=True, index=True
    )

    raw_payload: Mapped[dict] = mapped_column(JSON)  # original parsed fields, source of truth
    normalized: Mapped[dict] = mapped_column(JSON, default=dict)  # Sentinel's normalized schema

    host: Mapped[Optional["Host"]] = relationship(back_populates="events")  # noqa: F821


class Anomaly(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Oracle's output: a statistically unusual event or event-cluster relative to
    a host/identity baseline, prior to any attacker-intent interpretation.
    """
    __tablename__ = "anomalies"

    event_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("events.id"), nullable=True, index=True
    )
    host_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("hosts.id"), nullable=True)
    identity_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("identities.id"), nullable=True
    )

    anomaly_score: Mapped[float] = mapped_column(Float)  # Isolation Forest decision_function, normalized 0-1
    detector: Mapped[str] = mapped_column(String(64), default="isolation_forest")
    feature_vector: Mapped[dict] = mapped_column(JSON)  # features used, for explainability
    baseline_summary: Mapped[dict] = mapped_column(JSON, default=dict)  # what "normal" looked like
    explanation: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)  # human-readable WHY
