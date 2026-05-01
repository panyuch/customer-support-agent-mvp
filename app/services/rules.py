from __future__ import annotations

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "logistics": [
        "物流", "快递", "发货", "配送", "没收到", "未收到", "到货", "签收", "运单", "仓库", "包裹", "退货地址",
        "shipping", "delivery", "parcel", "tracking",
    ],
    "refund_billing": [
        "退款", "退钱", "发票", "支付", "付款", "扣款", "账单", "费用", "优惠券", "价格", "开票", "收据",
        "refund", "invoice", "billing", "payment", "charge",
    ],
    "technical": [
        "登录", "登不上", "报错", "错误", "无法", "不能", "bug", "崩溃", "验证码", "接口", "api", "密码", "卡住",
        "故障", "系统", "页面", "白屏", "闪退", "timeout", "error", "crash", "login",
    ],
    "sales": [
        "报价", "购买", "套餐", "试用", "续费", "升级", "合作", "咨询", "演示", "合同", "价格方案",
        "quote", "pricing", "trial", "demo", "upgrade", "sales",
    ],
    "account": [
        "账号", "账户", "绑定", "解绑", "实名", "资料", "手机号", "邮箱", "权限", "成员", "组织", "角色",
        "account", "permission", "user", "role",
    ],
    "complaint": [
        "投诉", "差评", "生气", "愤怒", "欺骗", "失望", "赔偿", "曝光", "维权", "不满意", "垃圾", "太差",
        "complaint", "angry", "terrible", "compensation",
    ],
}

INTENT_BY_CATEGORY: dict[str, str] = {
    "logistics": "logistics_status_or_return",
    "refund_billing": "refund_or_billing_request",
    "technical": "technical_support",
    "sales": "sales_consultation",
    "account": "account_management",
    "complaint": "complaint_escalation",
    "general": "general_inquiry",
}

ROUTING_RULES: dict[str, dict[str, object]] = {
    "logistics": {"team": "logistics_support", "sla_hours": 12, "assignee": "物流客服组"},
    "refund_billing": {"team": "finance_support", "sla_hours": 8, "assignee": "财务/售后组"},
    "technical": {"team": "technical_support", "sla_hours": 6, "assignee": "技术支持组"},
    "sales": {"team": "sales", "sla_hours": 24, "assignee": "销售顾问组"},
    "account": {"team": "account_support", "sla_hours": 12, "assignee": "账号支持组"},
    "complaint": {"team": "customer_success_escalation", "sla_hours": 4, "assignee": "客诉升级组"},
    "general": {"team": "general_support", "sla_hours": 24, "assignee": "一线客服组"},
}

NEGATIVE_TERMS = [
    "不行", "无法", "不能", "报错", "错误", "失败", "崩溃", "投诉", "生气", "失望", "差评", "退款", "赔偿",
    "垃圾", "太差", "严重", "紧急", "urgent", "angry", "bad", "terrible", "failed", "error",
]

POSITIVE_TERMS = ["谢谢", "感谢", "满意", "很好", "方便", "喜欢", "thanks", "good", "great"]

URGENCY_TERMS = [
    "紧急", "马上", "立即", "尽快", "严重", "宕机", "无法下单", "无法支付", "不能使用", "大面积", "阻塞", "deadline",
    "urgent", "asap", "critical", "blocked", "production down",
]

HIGH_RISK_CATEGORIES = {"refund_billing", "complaint", "account"}
