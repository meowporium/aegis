import uuid
from typing import Optional

from sqlalchemy import String, Float, ForeignKey, JSON, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import UUIDPrimaryKeyMixin, TimestampMixin
from app.models.enums import AgentName


class AgentRun(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Audit trail for every agent invocation in the LangGraph pipeline.
    Powers the 'Every AI decision must explain WHY' requirement and lets the
    UI show live agent status (Sentinel ingesting, Oracle scoring, ...).
    """
    __tablename__ = "agent_runs"

    agent: Mapped[AgentName] = mapped_column(SAEnum(AgentName), index=True)
    status: Mapped[str] = mapped_column(String(32), default="running")  # running/success/error
    input_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    output_summary: Mapped[dict] = mapped_column(JSON, default=dict)
    reasoning_trace: Mapped[Optional[str]] = mapped_column(String(8000), nullable=True)  # chain-of-thought/explanation
    duration_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True)
    correlation_id: Mapped[Optional[str]] = mapped_column(String(64), index=True, nullable=True)  # ties agents in one pipeline pass together


class CommanderConversation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A chat session with the Commander agent (analyst asking about threats)."""
    __tablename__ = "commander_conversations"

    title: Mapped[str] = mapped_column(String(255), default="New conversation")
    threat_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("threats.id"), nullable=True
    )

    messages: Mapped[list["CommanderMessage"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="CommanderMessage.created_at"
    )


class CommanderMessage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "commander_messages"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("commander_conversations.id")
    )
    role: Mapped[str] = mapped_column(String(16))  # user / assistant
    content: Mapped[str] = mapped_column(String(8000))
    citations: Mapped[list] = mapped_column(JSON, default=list)  # MITRE/CVE/source refs used in the answer

    conversation: Mapped["CommanderConversation"] = relationship(back_populates="messages")
