# 客服工单自动分流与回复 MVP

## 📸 项目截图

| 管理后台 | API 文档 |
|---------|---------|
| ![管理后台](docs/screenshots/admin.png) | ![API文档](docs/screenshots/api-docs.png) |

![终端运行](docs/screenshots/terminal.png)

这是一个可直接运行的 Agent 客服工单 MVP：用户提交工单后，系统自动完成 **分类识别 -> 优先级判断 -> 团队分流 -> 回复草稿生成 -> 人工审核/发送**。

默认使用规则分类器和模板回复，不需要任何大模型 API Key。你也可以把 `LLM_PROVIDER` 改成 `openai`，让系统优先调用 OpenAI Responses API 生成回复草稿；调用失败时会自动回退模板。

## 功能清单

- 工单创建、列表、详情、重新处理、草稿修改、标记发送
- 自动分类：物流、退款/账单、技术、销售、账号、投诉、通用
- 自动分流：根据分类、情绪和紧急程度分配到对应团队
- 自动回复：离线模板回复；可选 OpenAI 回复生成
- 风险控制：退款、投诉、账号类和紧急类默认不自动发送，只生成待审核草稿
- SQLite 持久化，适合 MVP 演示和二次开发
- Web 管理台：`/`
- API 文档：`/docs`
- 单元测试与 Docker 启动文件

## 本地启动

```bash
cd customer-support-agent-mvp
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python scripts/seed_demo.py
uvicorn app.main:app --reload
```

打开：

- 管理台：http://127.0.0.1:8000
- API 文档：http://127.0.0.1:8000/docs

## Docker 启动

```bash
cd customer-support-agent-mvp
cp .env.example .env
docker compose up --build
```

## 示例 API

```bash
curl -X POST http://127.0.0.1:8000/api/tickets \
  -H 'Content-Type: application/json' \
  -d '{
    "external_id": "demo-api-1001",
    "customer_name": "张先生",
    "customer_email": "zhang@example.com",
    "channel": "web",
    "title": "付款后系统一直报错，无法登录",
    "content": "我刚刚付款升级套餐，但是登录后台一直显示 error，业务今天要用，请尽快处理。"
  }'
```

## 使用 OpenAI 生成回复草稿（可选）

编辑 `.env`：

```env
LLM_PROVIDER="openai"
OPENAI_API_KEY="你的 API Key"
OPENAI_MODEL="gpt-5.2"
```

然后重启服务。注意：本项目仍会保留规则分类和安全判断；退款、投诉、账号、紧急工单默认只进入人工审核，不自动发送。

## 目录结构

```text
customer-support-agent-mvp/
├── app/
│   ├── main.py                  # FastAPI 路由入口
│   ├── config.py                # 环境变量配置
│   ├── db.py                    # 数据库连接
│   ├── models.py                # SQLAlchemy 模型
│   ├── schemas.py               # Pydantic 请求/响应模型
│   ├── services/
│   │   ├── agent.py             # Agent 编排：分类、分流、回复、状态决策
│   │   ├── classifier.py        # 可解释规则分类器
│   │   ├── router.py            # 分流规则
│   │   ├── responder.py         # 模板回复 + 可选 OpenAI 回复
│   │   └── rules.py             # 关键词、团队、SLA、风险规则
│   └── static/index.html        # 简单管理台
├── scripts/
│   ├── seed_demo.py             # 初始化演示数据
│   └── run_demo_request.py      # API 调用示例
├── tests/                       # pytest 测试
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── requirements.txt
└── .env.example
```

## 二次开发建议

1. 对接真实工单系统：把邮件、企微、飞书、Zendesk、Intercom 等入口转换成 `POST /api/tickets`。
2. 增强分类器：将 `TicketClassifier` 替换为训练好的文本分类模型，或加入向量检索/历史工单相似案例。
3. 增强回复：把 FAQ、商品政策、SOP 文档接入检索，再让回复生成器引用知识库。
4. 增加审批流：高风险工单必须人工确认，低风险高置信度工单可配置自动发送。
5. 增加多租户和权限：生产环境需要坐席登录、角色权限、审计日志和数据隔离。

## 测试

```bash
pytest -q
```
