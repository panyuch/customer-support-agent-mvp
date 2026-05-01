import os
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_support_agent.db"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402


def test_create_ticket_api() -> None:
    test_db = Path("test_support_agent.db")
    if test_db.exists():
        test_db.unlink()
    init_db()
    client = TestClient(app)
    res = client.post(
        "/api/tickets",
        json={
            "external_id": "pytest-001",
            "customer_name": "测试客户",
            "customer_email": "test@example.com",
            "channel": "web",
            "title": "快递没收到",
            "content": "物流显示签收，但我没有收到包裹，请帮忙查询。",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["category"] == "logistics"
    assert data["routed_team"] == "logistics_support"
    assert data["reply_draft"]
