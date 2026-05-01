from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

import json

import httpx

payload = {
    "external_id": "api-demo-001",
    "customer_name": "API 客户",
    "customer_email": "api@example.com",
    "channel": "api",
    "title": "登录后页面白屏，业务无法继续",
    "content": "今天早上开始系统登录后白屏，刷新也不行，影响生产使用，请马上处理。",
}

response = httpx.post("http://127.0.0.1:8000/api/tickets", json=payload, timeout=10)
response.raise_for_status()
print(json.dumps(response.json(), ensure_ascii=False, indent=2))
