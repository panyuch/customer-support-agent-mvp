from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import DateTime, Float, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    external_id: Mapped[Optional[str]] = mapped_column(String(100), unique=True, index=True, nullable=True)

    customer_name: Mapped[str] = mapped_column(String(120), default="客户")
    customer_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    channel: Mapped[str] = mapped_column(String(40), default="web")

    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)

    category: Mapped[str] = mapped_column(String(80), default="general")
    intent: Mapped[str] = mapped_column(String(120), default="general_inquiry")
    sentiment: Mapped[str] = mapped_column(String(40), default="neutral")
    priority: Mapped[str] = mapped_column(String(40), default="medium")

    routed_team: Mapped[str] = mapped_column(String(120), default="general_support")
    assignee: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    sla_hours: Mapped[int] = mapped_column(Integer, default=24)

    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(40), default="pending_review")

    reply_draft: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reply_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    events: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
