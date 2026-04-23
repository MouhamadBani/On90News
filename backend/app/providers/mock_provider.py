from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.text import normalize_text, tokenize_keywords
from app.providers.base_provider import BaseProvider, NormalizedProviderArticle


class MockProvider(BaseProvider):
    provider_name = "mock"

    def fetch_articles(self, query: str) -> list[dict[str, Any]]:
        articles = self._build_article_bank()
        tokens = tokenize_keywords(query)
        if not tokens:
            return articles

        matched: list[dict[str, Any]] = []
        for article in articles:
            haystack = normalize_text(
                " ".join(
                    [
                        article.get("title", ""),
                        article.get("content", ""),
                        article.get("summary", ""),
                        article.get("company", ""),
                        article.get("topic", ""),
                    ]
                )
            )
            if any(token in haystack for token in tokens):
                matched.append(article)

        return matched if matched else articles[:6]

    def normalize(self, article: dict[str, Any]) -> NormalizedProviderArticle:
        published_at_raw = article.get("published_at")
        if isinstance(published_at_raw, str):
            published_at = datetime.fromisoformat(published_at_raw)
        elif isinstance(published_at_raw, datetime):
            published_at = published_at_raw
        else:
            published_at = datetime.now(timezone.utc)

        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)

        return NormalizedProviderArticle(
            title=str(article.get("title", "")).strip(),
            content=str(article.get("content", "")).strip() or None,
            summary=str(article.get("summary", "")).strip() or None,
            source=str(article.get("source", "")).strip(),
            published_at=published_at,
            url=str(article.get("url", "")).strip(),
            company=str(article.get("company", "")).strip() or None,
            raw_metadata={
                "provider": self.provider_name,
                "provider_article_id": article.get("id"),
                "topic": article.get("topic"),
                "confidence_hint": article.get("confidence_hint"),
            },
        )

    def _build_article_bank(self) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [
            {
                "id": "mock-001",
                "title": "Reuters: Apple lifts annual guidance after iPhone demand stabilizes",
                "content": (
                    "Apple leadership cited stronger services momentum and resilient premium demand "
                    "in its latest executive briefing."
                ),
                "summary": "Guidance outlook improved after regional demand checks.",
                "source": "Reuters",
                "published_at": now - timedelta(hours=5),
                "url": "https://example.mock/reuters/apple-guidance-upside",
                "company": "Apple",
                "topic": "Quarterly Earnings and Guidance",
                "confidence_hint": "multi-source",
            },
            {
                "id": "mock-002",
                "title": "Bloomberg: Apple guidance revision points to stronger services trajectory",
                "content": (
                    "Executives signaled higher full-year confidence as product mix and services "
                    "contribution outperformed assumptions."
                ),
                "summary": "Overlapping guidance story with independent confirmation.",
                "source": "Bloomberg",
                "published_at": now - timedelta(hours=7),
                "url": "https://example.mock/bloomberg/apple-guidance-revision",
                "company": "Apple",
                "topic": "Quarterly Earnings and Guidance",
                "confidence_hint": "multi-source",
            },
            {
                "id": "mock-003",
                "title": "SEC filing: Apple updates assumptions and forward guidance disclosures",
                "content": (
                    "The filing outlines revised assumptions, downside risks, and timing sensitivity "
                    "for future quarters."
                ),
                "summary": "Official filing corroborates guidance update narrative.",
                "source": "SEC",
                "published_at": now - timedelta(hours=4),
                "url": "https://example.mock/sec/apple-filing-guidance",
                "company": "Apple",
                "topic": "Regulatory and Compliance Filings",
                "confidence_hint": "official",
            },
            {
                "id": "mock-011",
                "title": "Reuters: Apple announces CEO succession timeline in board update",
                "content": (
                    "Apple said its board approved a staged CEO succession framework, with "
                    "leadership transition milestones communicated to investors."
                ),
                "summary": "Apple board outlined the sequence and governance controls for CEO transition planning.",
                "source": "Reuters",
                "published_at": now - timedelta(hours=3),
                "url": "https://example.mock/reuters/apple-ceo-succession-timeline",
                "company": "Apple",
                "topic": "Leadership and Executive Changes",
                "confidence_hint": "multi-source",
            },
            {
                "id": "mock-012",
                "title": "Bloomberg: Apple leadership transition signals new CEO handover window",
                "content": (
                    "People familiar with the plan said Apple is narrowing a handover window for "
                    "its next chief executive while maintaining continuity controls."
                ),
                "summary": "Second-source report indicates a defined Apple CEO handover window.",
                "source": "Bloomberg",
                "published_at": now - timedelta(hours=6),
                "url": "https://example.mock/bloomberg/apple-new-ceo-handover-window",
                "company": "Apple",
                "topic": "Leadership and Executive Changes",
                "confidence_hint": "multi-source",
            },
            {
                "id": "mock-013",
                "title": "SEC filing: Apple discloses executive leadership transition governance",
                "content": (
                    "Apple disclosed governance safeguards, board oversight, and continuity controls "
                    "related to planned executive leadership transition."
                ),
                "summary": "Official filing supports ongoing Apple executive transition narrative.",
                "source": "SEC",
                "published_at": now - timedelta(hours=2),
                "url": "https://example.mock/sec/apple-executive-transition-governance",
                "company": "Apple",
                "topic": "Leadership and Executive Changes",
                "confidence_hint": "official",
            },
            {
                "id": "mock-004",
                "title": "WSJ: Tesla board reviews rollout window for lower-cost platform",
                "content": (
                    "Board-level review focused on launch sequencing, margin targets, and "
                    "factory allocation options."
                ),
                "summary": "Strategic timing under review for next platform wave.",
                "source": "WSJ",
                "published_at": now - timedelta(days=2, hours=2),
                "url": "https://example.mock/wsj/tesla-platform-window",
                "company": "Tesla",
                "topic": "Leadership and Strategic Moves",
                "confidence_hint": "single-source",
            },
            {
                "id": "mock-005",
                "title": "CNBC: Tesla leadership evaluates platform launch and margin safeguards",
                "content": (
                    "Management commentary emphasized disciplined launch economics and selective "
                    "capacity prioritization."
                ),
                "summary": "Overlapping Tesla platform narrative from another source.",
                "source": "CNBC",
                "published_at": now - timedelta(days=2, hours=4),
                "url": "https://example.mock/cnbc/tesla-platform-evaluation",
                "company": "Tesla",
                "topic": "Leadership and Strategic Moves",
                "confidence_hint": "multi-source",
            },
            {
                "id": "mock-006",
                "title": "Reuters: NVIDIA secures extended cloud GPU capacity commitments",
                "content": (
                    "New multiyear agreements improve visibility for data-center revenue planning."
                ),
                "summary": "Capacity commitments support medium-term revenue confidence.",
                "source": "Reuters",
                "published_at": now - timedelta(days=4),
                "url": "https://example.mock/reuters/nvidia-capacity-commitments",
                "company": "NVIDIA",
                "topic": "Leadership and Strategic Moves",
                "confidence_hint": "multi-source",
            },
            {
                "id": "mock-007",
                "title": "Reuters: NVIDIA secures extended cloud GPU capacity commitments",
                "content": (
                    "New multiyear agreements improve visibility for data-center revenue planning, "
                    "according to people briefed."
                ),
                "summary": "Intentional same-source overlap to test dedupe.",
                "source": "Reuters",
                "published_at": now - timedelta(days=4),
                "url": "https://example.mock/reuters/nvidia-capacity-commitments?dup=1",
                "company": "NVIDIA",
                "topic": "Leadership and Strategic Moves",
                "confidence_hint": "duplicate",
            },
            {
                "id": "mock-008",
                "title": "Financial Times: Microsoft expands regional AI infrastructure partnerships",
                "content": (
                    "European operators signed a framework focused on capacity scale and compliance "
                    "boundaries for enterprise workloads."
                ),
                "summary": "Infrastructure partnership intended to improve sovereign AI posture.",
                "source": "Financial Times",
                "published_at": now - timedelta(days=1, hours=6),
                "url": "https://example.mock/ft/microsoft-ai-infrastructure",
                "company": "Microsoft",
                "topic": "Leadership and Strategic Moves",
                "confidence_hint": "single-source",
            },
            {
                "id": "mock-009",
                "title": "Forbes: Analysts debate Tesla gross margin resilience into next cycle",
                "content": (
                    "Coverage highlights the tension between demand elasticity and competitive "
                    "pricing pressure."
                ),
                "summary": "Opinion-heavy lens on Tesla margin durability.",
                "source": "Forbes",
                "published_at": now - timedelta(days=6, hours=3),
                "url": "https://example.mock/forbes/tesla-margin-resilience",
                "company": "Tesla",
                "topic": "Quarterly Earnings and Guidance",
                "confidence_hint": "opinion",
            },
            {
                "id": "mock-010",
                "title": "Bloomberg: NVIDIA customer commitments improve visibility into 2027 demand",
                "content": (
                    "Enterprise and hyperscaler buyers are extending reservation horizons for "
                    "advanced accelerators."
                ),
                "summary": "Second-source confirmation for NVIDIA commitment narrative.",
                "source": "Bloomberg",
                "published_at": now - timedelta(days=4, hours=1),
                "url": "https://example.mock/bloomberg/nvidia-demand-visibility",
                "company": "NVIDIA",
                "topic": "Leadership and Strategic Moves",
                "confidence_hint": "multi-source",
            },
        ]
