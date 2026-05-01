from __future__ import annotations

from dataclasses import dataclass

from .classifier import ClassificationResult
from .rules import ROUTING_RULES


@dataclass(slots=True)
class RouteResult:
    team: str
    assignee: str
    sla_hours: int
    reason: str


class TicketRouter:
    def route(self, classification: ClassificationResult) -> RouteResult:
        rule = ROUTING_RULES.get(classification.category, ROUTING_RULES["general"])
        team = str(rule["team"])
        assignee = str(rule["assignee"])
        sla_hours = int(rule["sla_hours"])

        # Escalate severe technical issues to incident response.
        if classification.category == "technical" and classification.priority == "urgent":
            return RouteResult(
                team="incident_response",
                assignee="P0/P1 值班工程师",
                sla_hours=2,
                reason="技术类紧急工单，进入事故响应队列",
            )

        if classification.category == "complaint" and classification.priority in {"high", "urgent"}:
            return RouteResult(
                team="vip_escalation",
                assignee="客诉升级负责人",
                sla_hours=2,
                reason="高情绪/客诉风险，升级处理",
            )

        return RouteResult(
            team=team,
            assignee=assignee,
            sla_hours=sla_hours,
            reason=f"按分类 {classification.category} 分配到 {team}",
        )
