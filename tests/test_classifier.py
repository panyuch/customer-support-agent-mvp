from app.services.classifier import TicketClassifier


def test_classifier_routes_technical_urgent() -> None:
    result = TicketClassifier().classify(
        "系统宕机无法登录",
        "生产环境登录后一直 error，业务完全不能使用，请马上处理",
    )
    assert result.category == "technical"
    assert result.priority == "urgent"
    assert result.confidence >= 0.6


def test_classifier_routes_refund() -> None:
    result = TicketClassifier().classify("申请退款", "重复扣款，需要退款并重开发票")
    assert result.category == "refund_billing"
    assert result.intent == "refund_or_billing_request"
