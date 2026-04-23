from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from app.core.config import settings
from app.core.language import LanguageCode, is_french
from app.core.scoring import recency_weight
from app.core.text import normalize_text
from app.models import Article

EVENT_TYPE_KEYWORDS: dict[str, set[str]] = {
    "regulatory": {"regulatory", "sec", "filing", "investigation", "sanction"},
    "financial": {"earnings", "guidance", "revenue", "margin", "profit", "loss"},
    "operational": {"supply chain", "outage", "delay", "factory", "production"},
    "leadership": {"ceo", "cfo", "leadership", "board", "succession"},
    "legal": {"lawsuit", "litigation", "settlement", "court"},
    "strategic": {"acquisition", "merger", "divestiture", "partnership"},
}
SEVERITY_TERMS = {
    "critical",
    "material",
    "major",
    "severe",
    "urgent",
    "significant",
    "suspension",
    "default",
    "bankruptcy",
    "halt",
}
SYSTEMIC_TERMS = {
    "global",
    "worldwide",
    "marketwide",
    "cross border",
    "systemic",
    "industrywide",
    "macro",
}


@dataclass
class ImpactComputation:
    score: float
    label: str
    explanation: str
    event_type: str
    event_type_signal: float
    prominence_signal: float
    affected_entities_signal: float
    severity_signal: float
    official_signal: float
    systemic_signal: float
    recency_signal: float


def impact_label(score: float) -> str:
    if score < 30:
        return "Low"
    if score < 55:
        return "Medium"
    if score < 75:
        return "High"
    return "Critical"


def compute_impact(
    evidence_articles: Iterable[Article],
    *,
    language: LanguageCode = "en",
) -> ImpactComputation:
    articles = list(evidence_articles)
    if not articles:
        return ImpactComputation(
            score=0.0,
            label="Low",
            explanation=_impact_explanation(
                label="Low",
                score=0.0,
                event_type="general",
                event_type_signal=0.0,
                prominence_signal=0.0,
                entities_signal=0.0,
                severity_signal=0.0,
                official_signal=0.0,
                systemic_signal=0.0,
                recency_signal=0.0,
                language=language,
            ),
            event_type="general",
            event_type_signal=0.0,
            prominence_signal=0.0,
            affected_entities_signal=0.0,
            severity_signal=0.0,
            official_signal=0.0,
            systemic_signal=0.0,
            recency_signal=0.0,
        )

    event_type, event_type_signal = _event_type_signal(articles)
    prominence_signal = _prominence_signal(articles)
    entities_signal = _affected_entities_signal(articles)
    severity_signal = _severity_signal(articles)
    official_signal = _official_signal(articles)
    systemic_signal = _systemic_signal(articles)
    recency_signal = _recency_signal(articles)

    weighted = (
        settings.impact_event_type_weight * event_type_signal
        + settings.impact_prominence_weight * prominence_signal
        + settings.impact_entities_weight * entities_signal
        + settings.impact_severity_weight * severity_signal
        + settings.impact_official_weight * official_signal
        + settings.impact_systemic_weight * systemic_signal
        + settings.impact_recency_weight * recency_signal
    )
    score = round(min(max(weighted * 100.0, 0.0), 100.0), 2)
    label = impact_label(score)
    explanation = _impact_explanation(
        label=label,
        score=score,
        event_type=event_type,
        event_type_signal=event_type_signal,
        prominence_signal=prominence_signal,
        entities_signal=entities_signal,
        severity_signal=severity_signal,
        official_signal=official_signal,
        systemic_signal=systemic_signal,
        recency_signal=recency_signal,
        language=language,
    )
    return ImpactComputation(
        score=score,
        label=label,
        explanation=explanation,
        event_type=event_type,
        event_type_signal=round(event_type_signal, 4),
        prominence_signal=round(prominence_signal, 4),
        affected_entities_signal=round(entities_signal, 4),
        severity_signal=round(severity_signal, 4),
        official_signal=round(official_signal, 4),
        systemic_signal=round(systemic_signal, 4),
        recency_signal=round(recency_signal, 4),
    )


def _event_type_signal(articles: list[Article]) -> tuple[str, float]:
    scores: dict[str, int] = {key: 0 for key in EVENT_TYPE_KEYWORDS}
    for article in articles:
        text = normalize_text(f"{article.title} {article.summary or ''}")
        for event_type, terms in EVENT_TYPE_KEYWORDS.items():
            for term in terms:
                if term in text:
                    scores[event_type] += 1

    event_type = max(scores.items(), key=lambda item: item[1])[0]
    top_hits = scores[event_type]
    signal = min(top_hits / max(len(articles), 1), 1.0)
    if top_hits == 0:
        return "general", 0.35
    return event_type, max(signal, 0.45)


def _prominence_signal(articles: list[Article]) -> float:
    ticker_backed = sum(
        1
        for article in articles
        if article.company is not None and bool(article.company.ticker)
    )
    return min(ticker_backed / max(len(articles), 1), 1.0)


def _affected_entities_signal(articles: list[Article]) -> float:
    unique_companies = len(
        {
            article.company_id
            for article in articles
            if article.company_id is not None
        }
    )
    if unique_companies <= 1:
        return 0.35
    if unique_companies == 2:
        return 0.55
    if unique_companies == 3:
        return 0.72
    return 0.88


def _severity_signal(articles: list[Article]) -> float:
    hits = 0
    for article in articles:
        text = normalize_text(f"{article.title} {article.summary or ''}")
        if any(term in text for term in SEVERITY_TERMS):
            hits += 1
    return min(hits / max(len(articles), 1), 1.0)


def _official_signal(articles: list[Article]) -> float:
    return 1.0 if any(article.source and article.source.is_official for article in articles) else 0.0


def _systemic_signal(articles: list[Article]) -> float:
    hits = 0
    for article in articles:
        text = normalize_text(f"{article.title} {article.summary or ''}")
        if any(term in text for term in SYSTEMIC_TERMS):
            hits += 1
    return min(hits / max(len(articles), 1), 1.0)


def _recency_signal(articles: list[Article]) -> float:
    newest = max((article.published_at for article in articles), default=datetime.utcnow())
    return min(max(recency_weight(newest), 0.0), 1.0)


def _impact_explanation(
    *,
    label: str,
    score: float,
    event_type: str,
    event_type_signal: float,
    prominence_signal: float,
    entities_signal: float,
    severity_signal: float,
    official_signal: float,
    systemic_signal: float,
    recency_signal: float,
    language: LanguageCode,
) -> str:
    if is_french(language):
        return (
            f"Impact {label} ({score:.2f}) pilote par type_evenement={event_type}({event_type_signal:.2f}), "
            f"prominence={prominence_signal:.2f}, entites_affectees={entities_signal:.2f}, "
            f"severite={severity_signal:.2f}, officiel={official_signal:.2f}, "
            f"systemique={systemic_signal:.2f}, recence={recency_signal:.2f}."
        )
    return (
        f"Impact {label} ({score:.2f}) driven by event_type={event_type}({event_type_signal:.2f}), "
        f"prominence={prominence_signal:.2f}, affected_entities={entities_signal:.2f}, "
        f"severity={severity_signal:.2f}, official={official_signal:.2f}, "
        f"systemic={systemic_signal:.2f}, recency={recency_signal:.2f}."
    )

