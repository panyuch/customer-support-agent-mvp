from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import Ticket
from app.schemas import TicketCreate

from .classifier import TicketClassifier
from .responder import build_responder
from .router import TicketRouter
from .rules import HIGH_RISK_CATEGORIES


class TicketAgent:
    """Orchestrates classify -> route -> draft reply -> review/auto-send decision."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.classifier = TicketClassifier()
        self.router = TicketRouter()
        self.responder = build_responder(self.settings)

    def create_ticket(self, db: Session, payload: TicketCreate) -> Ticket:
        if payload.external_id:
            existing = db.scalar(select(Ticket).where(Ticket.external_id == payload.external_id))
            if existing:
                return existing

        ticket = Ticket(
            external_id=payload.external_id,
            customer_name=payload.customer_name,
            customer_email=payload.customer_email,
            channel=payload.channel,
            title=payload.title,
            content=payload.content,
            events=[],
            tags=[],
        )
        db.add(ticket)
        db.flush()
        self.process_ticket(ticket, payload.priority_hint)
        db.commit()
        db.refresh(ticket)
        return ticket

    def process_ticket(self, ticket: Ticket, priority_hint: str | None = None) -> Ticket:
        classification = self.classifier.classify(ticket.title, ticket.content, priority_hint=priority_hint)
        route = self.router.route(classification)
        reply = self.responder.generate(ticket, classification, route)

        combined_confidence = round(min(classification.confidence, reply.confidence), 2)
        status = self._decide_status(classification.category, classification.priority, combined_confidence)

        ticket.category = classification.category
        ticket.intent = classification.intent
        ticket.sentiment = classification.sentiment
        ticket.priority = classification.priority
        ticket.confidence = combined_confidence
        ticket.routed_team = route.team
        ticket.assignee = route.assignee
        ticket.sla_hours = route.sla_hours
        ticket.reply_draft = reply.text
        ticket.tags = classification.tags
        ticket.status = status
        if status == "auto_replied":
            ticket.reply_sent_at = datetime.now(timezone.utc)
        ticket.events = self._append_event(
            ticket.events,
            "agent_processed",
            {
                "category": classification.category,
                "intent": classification.intent,
                "priority": classification.priority,
                "sentiment": classification.sentiment,
                "confidence": combined_confidence,
                "route_team": route.team,
                "route_reason": route.reason,
                "reply_provider": reply.provider,
                "auto_send": status == "auto_replied",
                "evidence": classification.evidence,
            },
        )
        ticket.updated_at = datetime.now(timezone.utc)
        return ticket

    def mark_reply_sent(self, ticket: Ticket, operator_name: str, final_reply: str | None = None) -> Ticket:
        if final_reply:
            ticket.reply_draft = final_reply
        ticket.status = "sent"
        ticket.reply_sent_at = datetime.now(timezone.utc)
        ticket.events = self._append_event(
            ticket.events,
            "reply_sent",
            {"operator_name": operator_name, "final_reply_length": len(ticket.reply_draft or "")},
        )
        ticket.updated_at = datetime.now(timezone.utc)
        return ticket

    def _decide_status(self, category: str, priority: str, confidence: float) -> str:
        high_risk = category in HIGH_RISK_CATEGORIES or priority == "urgent"
        if self.settings.allow_auto_send and not high_risk and confidence >= self.settings.auto_send_threshold:
            return "auto_replied"
        if confidence >= self.settings.review_threshold:
            return "draft_ready"
        return "pending_review"

    @staticmethod
    def _append_event(events: list[dict[str, Any]] | None, name: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
        current = list(events or [])
        current.append(
            {
                "name": name,
                "at": datetime.now(timezone.utc).isoformat(),
                "payload": payload,
            }
        )
        return current
