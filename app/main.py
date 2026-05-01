from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db, init_db
from .models import Ticket
from .schemas import MetricsOut, SendReplyRequest, TicketCreate, TicketList, TicketOut, TicketUpdateDraft
from .services.agent import TicketAgent
from .services.rules import ROUTING_RULES

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="客服工单自动分类、分流和回复草稿生成 MVP",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


@app.post("/api/tickets", response_model=TicketOut, status_code=201)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)) -> Ticket:
    agent = TicketAgent(settings)
    return agent.create_ticket(db, payload)


@app.get("/api/tickets", response_model=TicketList)
def list_tickets(
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    team: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> TicketList:
    stmt = select(Ticket)
    count_stmt = select(func.count(Ticket.id))
    conditions = []
    if status:
        conditions.append(Ticket.status == status)
    if category:
        conditions.append(Ticket.category == category)
    if team:
        conditions.append(Ticket.routed_team == team)
    for condition in conditions:
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    total = db.scalar(count_stmt) or 0
    items = list(db.scalars(stmt.order_by(Ticket.created_at.desc()).offset(offset).limit(limit)))
    return TicketList(total=total, items=items)


@app.get("/api/tickets/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: int, db: Session = Depends(get_db)) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    return ticket


@app.patch("/api/tickets/{ticket_id}/draft", response_model=TicketOut)
def update_draft(ticket_id: int, payload: TicketUpdateDraft, db: Session = Depends(get_db)) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    ticket.reply_draft = payload.reply_draft
    ticket.status = "draft_ready"
    db.commit()
    db.refresh(ticket)
    return ticket


@app.post("/api/tickets/{ticket_id}/reply/send", response_model=TicketOut)
def send_reply(ticket_id: int, payload: SendReplyRequest, db: Session = Depends(get_db)) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    agent = TicketAgent(settings)
    agent.mark_reply_sent(ticket, payload.operator_name, payload.final_reply)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.post("/api/tickets/{ticket_id}/reprocess", response_model=TicketOut)
def reprocess_ticket(ticket_id: int, db: Session = Depends(get_db)) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="工单不存在")
    agent = TicketAgent(settings)
    agent.process_ticket(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.get("/api/metrics", response_model=MetricsOut)
def metrics(db: Session = Depends(get_db)) -> MetricsOut:
    total = db.scalar(select(func.count(Ticket.id))) or 0
    return MetricsOut(
        total=total,
        by_status=_group_count(db, Ticket.status),
        by_category=_group_count(db, Ticket.category),
        by_team=_group_count(db, Ticket.routed_team),
        auto_send_threshold=settings.auto_send_threshold,
        review_threshold=settings.review_threshold,
    )


@app.get("/api/routing-rules")
def routing_rules() -> dict[str, dict[str, object]]:
    return ROUTING_RULES


def _group_count(db: Session, column) -> dict[str, int]:
    rows = db.execute(select(column, func.count(Ticket.id)).group_by(column)).all()
    return {str(key): int(value) for key, value in rows}
