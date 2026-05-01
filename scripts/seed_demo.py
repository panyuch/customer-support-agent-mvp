from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import select

from app.db import SessionLocal, init_db
from app.models import Ticket
from app.schemas import TicketCreate
from app.services.agent import TicketAgent

SAMPLES = [
    TicketCreate(
        external_id="demo-technical-001",
        customer_name="张先生",
        customer_email="zhang@example.com",
        channel="web",
        title="付款后系统一直报错，无法登录",
        content="我刚刚付款升级套餐，但是登录后台一直显示 error，业务今天要用，请尽快处理。",
    ),
    TicketCreate(
        external_id="demo-refund-001",
        customer_name="李女士",
        customer_email="li@example.com",
        channel="email",
        title="申请退款和发票重开",
        content="订单重复扣款了，我需要退款，同时发票抬头也开错了，请帮我处理。",
    ),
    TicketCreate(
        external_id="demo-logistics-001",
        customer_name="王先生",
        channel="wechat",
        title="快递显示签收但我没收到",
        content="物流显示昨天已签收，但我们公司前台没有收到包裹，麻烦查一下运单。",
    ),
    TicketCreate(
        external_id="demo-sales-001",
        customer_name="赵经理",
        channel="web",
        title="咨询企业版报价和试用",
        content="我们大概 80 人使用，想了解企业版套餐、报价和试用流程。",
    ),
    TicketCreate(
        external_id="demo-complaint-001",
        customer_name="陈女士",
        channel="email",
        title="我要投诉客服处理太慢",
        content="这个问题拖了三天没人解决，我非常失望，准备给差评并要求赔偿。",
    ),
]


def main() -> None:
    init_db()
    agent = TicketAgent()
    with SessionLocal() as db:
        created = 0
        for payload in SAMPLES:
            exists = db.scalar(select(Ticket).where(Ticket.external_id == payload.external_id))
            if exists:
                continue
            agent.create_ticket(db, payload)
            created += 1
        print(f"Seed complete. Created {created} demo tickets.")


if __name__ == "__main__":
    main()
