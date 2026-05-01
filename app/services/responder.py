from __future__ import annotations

from dataclasses import dataclass
from textwrap import dedent
from typing import Optional

from app.config import Settings
from app.models import Ticket

from .classifier import ClassificationResult
from .router import RouteResult


@dataclass(slots=True)
class ReplyResult:
    text: str
    provider: str
    confidence: float


class TemplateResponder:
    provider = "template"

    def generate(self, ticket: Ticket, classification: ClassificationResult, route: RouteResult) -> ReplyResult:
        name = ticket.customer_name or "您好"
        greeting = f"{name}，您好！"
        empathy = self._empathy(classification.sentiment)
        body = self._body(ticket, classification, route)
        footer = dedent(
            f"""

            我们已将该问题分流至「{route.assignee}」，预计在 {route.sla_hours} 小时内给您下一步反馈。
            为了加快处理，请您直接回复本工单补充上述信息；若问题已解决，也可以告知我们关闭工单。

            谢谢您的理解与配合。
            """
        ).strip()
        text = f"{greeting}\n\n{empathy}\n\n{body}\n\n{footer}"
        reply_confidence = min(0.96, max(0.50, classification.confidence - 0.02))
        return ReplyResult(text=text, provider=self.provider, confidence=round(reply_confidence, 2))

    @staticmethod
    def _empathy(sentiment: str) -> str:
        if sentiment in {"negative", "very_negative"}:
            return "非常抱歉给您带来了不好的体验，我们已经优先记录并开始处理。"
        if sentiment == "positive":
            return "感谢您的反馈，我们会尽快协助您处理。"
        return "我们已收到您的反馈，会尽快协助您确认并处理。"

    @staticmethod
    def _body(ticket: Ticket, classification: ClassificationResult, route: RouteResult) -> str:
        category = classification.category
        title = ticket.title.strip()

        if category == "logistics":
            return dedent(
                f"""
                关于「{title}」，我们会先核对订单的发货、物流轨迹和签收状态。
                请您补充：订单号、收件手机号后四位、当前物流单号或截图。若确认物流异常，我们会协同仓库/承运商处理。
                """
            ).strip()
        if category == "refund_billing":
            return dedent(
                f"""
                关于「{title}」，我们会核对支付记录、订单状态和退款/开票条件。
                请您补充：订单号、支付渠道、支付时间、发票抬头或退款原因。涉及退款、赔付或发票修改时，需要人工复核后再确认结果。
                """
            ).strip()
        if category == "technical":
            return dedent(
                f"""
                关于「{title}」，我们会从账号、设备环境、报错信息和后台日志四个方向排查。
                请您补充：登录账号、发生时间、设备/浏览器版本、报错截图或接口返回信息。若影响生产使用，我们会按高优先级推进。
                """
            ).strip()
        if category == "sales":
            return dedent(
                f"""
                关于「{title}」，我们会安排顾问为您确认适合的套餐、报价和试用方案。
                请您补充：公司规模、预计使用人数、核心场景和期望上线时间，以便我们给出更准确的建议。
                """
            ).strip()
        if category == "account":
            return dedent(
                f"""
                关于「{title}」，我们会核对账号归属、权限范围和安全风险。
                请您补充：账号邮箱/手机号、组织名称、需要调整的权限或绑定信息。涉及账号安全的操作需要完成身份校验后处理。
                """
            ).strip()
        if category == "complaint":
            return dedent(
                f"""
                关于「{title}」，我们已按客诉升级流程记录。我们会复盘服务过程、订单/沟通记录，并由专人跟进。
                请您补充：相关订单号、沟通截图、期望解决方式。涉及赔付、退款或公开投诉风险时，将由升级负责人确认方案。
                """
            ).strip()

        return dedent(
            f"""
            关于「{title}」，我们已记录您的问题并进入一线客服队列。
            请您补充更多背景信息、相关订单号或截图，我们会据此进一步判断并给出处理方案。
            """
        ).strip()


class OpenAIResponder:
    provider = "openai"

    def __init__(self, settings: Settings, fallback: Optional[TemplateResponder] = None) -> None:
        self.settings = settings
        self.fallback = fallback or TemplateResponder()

    def generate(self, ticket: Ticket, classification: ClassificationResult, route: RouteResult) -> ReplyResult:
        if not self.settings.openai_api_key:
            return self.fallback.generate(ticket, classification, route)

        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.settings.openai_api_key)
            prompt = dedent(
                f"""
                请为客服工单生成一封中文回复草稿。要求：
                1. 语气专业、真诚，不承诺无法确认的退款/赔偿/技术结果。
                2. 根据分类和分流团队说明下一步动作。
                3. 明确列出需要客户补充的信息。
                4. 不超过 260 个中文字。

                客户姓名：{ticket.customer_name}
                标题：{ticket.title}
                内容：{ticket.content}
                分类：{classification.category}
                意图：{classification.intent}
                情绪：{classification.sentiment}
                优先级：{classification.priority}
                分流团队：{route.team} / {route.assignee}
                SLA：{route.sla_hours} 小时
                """
            ).strip()

            response = client.responses.create(
                model=self.settings.openai_model,
                instructions="你是资深中文客服主管，只输出可直接发送的客服回复草稿。",
                input=prompt,
            )
            text = (getattr(response, "output_text", None) or "").strip()
            if not text:
                return self.fallback.generate(ticket, classification, route)
            return ReplyResult(text=text, provider=self.provider, confidence=min(0.98, classification.confidence + 0.04))
        except Exception as exc:  # pragma: no cover - network/provider fallback
            fallback = self.fallback.generate(ticket, classification, route)
            fallback.text += f"\n\n[系统备注：OpenAI 生成失败，已回退模板。原因：{type(exc).__name__}]"
            return fallback


def build_responder(settings: Settings) -> TemplateResponder | OpenAIResponder:
    if settings.llm_provider.lower() == "openai":
        return OpenAIResponder(settings=settings)
    return TemplateResponder()
