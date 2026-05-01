from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .rules import (
    CATEGORY_KEYWORDS,
    INTENT_BY_CATEGORY,
    NEGATIVE_TERMS,
    POSITIVE_TERMS,
    URGENCY_TERMS,
)


@dataclass(slots=True)
class ClassificationResult:
    category: str
    intent: str
    sentiment: str
    priority: str
    confidence: float
    tags: list[str]
    evidence: dict[str, list[str] | int | float | str]


class TicketClassifier:
    """A deterministic, explainable classifier for MVP routing.

    It intentionally uses keyword/rule scoring so the project runs without any
    paid model. You can later replace this class with a model-backed classifier.
    """

    def classify(self, title: str, content: str, priority_hint: Optional[str] = None) -> ClassificationResult:
        text = self._normalize(f"{title}\n{content}")
        category_scores: dict[str, int] = {}
        matched_terms: dict[str, list[str]] = {}

        for category, keywords in CATEGORY_KEYWORDS.items():
            terms = [kw for kw in keywords if kw.lower() in text]
            if terms:
                # Longer Chinese phrases often carry stronger intent than single words.
                category_scores[category] = sum(max(1, min(3, len(kw) // 2)) for kw in terms)
                matched_terms[category] = terms
            else:
                category_scores[category] = 0

        sorted_scores = sorted(category_scores.items(), key=lambda item: item[1], reverse=True)
        top_category, top_score = sorted_scores[0]
        second_score = sorted_scores[1][1] if len(sorted_scores) > 1 else 0

        category = top_category if top_score > 0 else "general"
        sentiment = self._detect_sentiment(text)
        priority = self._detect_priority(text, category, sentiment, priority_hint)
        confidence = self._confidence(top_score, second_score, priority_hint)

        tags = [category, sentiment, priority]
        tags.extend(matched_terms.get(category, [])[:5])
        tags = list(dict.fromkeys(tags))

        return ClassificationResult(
            category=category,
            intent=INTENT_BY_CATEGORY.get(category, "general_inquiry"),
            sentiment=sentiment,
            priority=priority,
            confidence=confidence,
            tags=tags,
            evidence={
                "category_scores": str(category_scores),
                "matched_terms": matched_terms.get(category, []),
                "top_score": top_score,
                "second_score": second_score,
                "priority_hint": priority_hint or "",
            },
        )

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.lower().strip()
        text = re.sub(r"\s+", " ", text)
        return text

    @staticmethod
    def _detect_sentiment(text: str) -> str:
        negative = sum(1 for term in NEGATIVE_TERMS if term.lower() in text)
        positive = sum(1 for term in POSITIVE_TERMS if term.lower() in text)
        if negative >= positive + 2:
            return "very_negative"
        if negative > positive:
            return "negative"
        if positive > negative:
            return "positive"
        return "neutral"

    @staticmethod
    def _detect_priority(text: str, category: str, sentiment: str, priority_hint: Optional[str]) -> str:
        if priority_hint in {"low", "medium", "high", "urgent"}:
            return priority_hint

        urgency_hits = sum(1 for term in URGENCY_TERMS if term.lower() in text)
        if urgency_hits >= 2 or "宕机" in text or "production down" in text:
            return "urgent"
        if category == "complaint" or sentiment == "very_negative":
            return "high"
        if urgency_hits == 1 or category in {"technical", "refund_billing"} or sentiment == "negative":
            return "high"
        if category == "sales":
            return "medium"
        return "medium"

    @staticmethod
    def _confidence(top_score: int, second_score: int, priority_hint: Optional[str]) -> float:
        if top_score <= 0:
            return 0.38
        margin = max(0, top_score - second_score)
        base = 0.55 + min(0.30, top_score * 0.06) + min(0.10, margin * 0.03)
        if priority_hint:
            base += 0.03
        return round(min(0.98, base), 2)
