from typing import Optional

from sqlalchemy import String, Float, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base
from app.models.base import UUIDPrimaryKeyMixin, TimestampMixin


class Host(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A monitored endpoint/server/workload. Oracle baselines behavior per-host."""
    __tablename__ = "hosts"

    hostname: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    os_platform: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    criticality: Mapped[str] = mapped_column(String(16), default="medium")  # low/medium/high/crown_jewel
    is_isolated: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)  # 0-100 rolling score from Oracle
    tags: Mapped[Optional[dict]] = mapped_column(JSON, default=dict)

    events: Mapped[list["Event"]] = relationship(back_populates="host")  # noqa: F821


class Identity(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """A user/service account. Oracle baselines login/access behavior per-identity."""
    __tablename__ = "identities"

    username: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    is_privileged: Mapped[bool] = mapped_column(Boolean, default=False)
    is_disabled: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
