from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Channel = Literal["email", "web", "wechat", "phone", "api", "other"]
Priority = Literal["low", "medium", "high", "urgent"]
TicketStatus = Literal["pending_review", "draft_ready", "auto_replied", "sent", "closed"]


class TicketCreate(BaseModel):
    external_id: Optional[str] = Field(default=None, max_length=100)
    customer_name: str = Field(default="客户", max_length=120)
    customer_email: Optional[str] = Field(default=None, max_length=255)
    channel: Channel = "web"
    title: str = Field(..., min_length=2, max_length=255)
    content: str = Field(..., min_length=5, max_length=5000)
    priority_hint: Optional[Priority] = None

    @field_validator("customer_email")
    @classmethod
    def validate_email_like(cls, value: Optional[str]) -> Optional[str]:
        if not value:
            return value
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("customer_email 格式不正确")
        return value


class TicketUpdateDraft(BaseModel):
    reply_draft: str = Field(..., min_length=1, max_length=5000)


class SendReplyRequest(BaseModel):
    operator_name: str = Field(default="人工坐席", max_length=120)
    final_reply: Optional[str] = Field(default=None, max_length=5000)


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: Optional[str]
    customer_name: str
    customer_email: Optional[str]
    channel: str
    title: str
    content: str
    category: str
    intent: str
    sentiment: str
    priority: str
    routed_team: str
    assignee: Optional[str]
    sla_hours: int
    confidence: float
    status: str
    reply_draft: Optional[str]
    reply_sent_at: Optional[datetime]
    tags: list[str]
    events: list[dict]
    created_at: datetime
    updated_at: datetime


class TicketList(BaseModel):
    total: int
    items: list[TicketOut]


class MetricsOut(BaseModel):
    total: int
    by_status: dict[str, int]
    by_category: dict[str, int]
    by_team: dict[str, int]
    auto_send_threshold: float
    review_threshold: float
