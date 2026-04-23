from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from app.core.language import LanguageCode, is_french
from app.models.article import Article

TIER_WEIGHTS: dict[int, float] = {1: 1.0, 2: 0.7, 3: 0.3}
OFFICIAL_BONUS: float = 2.0


@dataclass
class CredibilityComputation:
    score: float
    label: str
    explanation: str
    tier_counts: dict[int, int]
    official_bonus: float
    independent_source_count: int
    article_count: int


def recency_weight(published_at: datetime) -> float:
    published_utc = (
        published_at
        if published_at.tzinfo is not None
        else published_at.replace(tzinfo=timezone.utc)
    )
    days_old = max((datetime.now(timezone.utc) - published_utc).days, 0)

    if days_old <= 1:
        return 1.0
    if days_old <= 7:
        return 0.9
    if days_old <= 30:
        return 0.75
    if days_old <= 90:
        return 0.6
    return 0.45


def score_label(score: float) -> str:
    if score < 2.0:
        return "Low"
    if score < 4.0:
        return "Moderate"
    if score < 6.0:
        return "High"
    return "Very High"


def compute_credibility(
    evidence_articles: Iterable[Article],
    context_label: str = "event cluster",
    language: LanguageCode = "en",
) -> CredibilityComputation:
    sorted_articles = sorted(evidence_articles, key=lambda item: item.published_at, reverse=True)
    deduped_by_source: dict[int, Article] = {}
    for article in sorted_articles:
        if article.source_id not in deduped_by_source:
            deduped_by_source[article.source_id] = article

    tier_counts = {1: 0, 2: 0, 3: 0}
    weighted_confirmations = 0.0
    official_present = False

    for article in deduped_by_source.values():
        tier = article.source.tier if article.source else 3
        tier = tier if tier in TIER_WEIGHTS else 3
        tier_counts[tier] += 1
        weighted_confirmations += TIER_WEIGHTS[tier] * recency_weight(article.published_at)
        if article.source and article.source.is_official:
            official_present = True

    official_bonus = OFFICIAL_BONUS if official_present else 0.0
    score = round(weighted_confirmations + official_bonus, 2)
    label = score_label(score)
    explanation = _build_credibility_explanation(
        context_label=context_label,
        independent_source_count=len(deduped_by_source),
        article_count=len(sorted_articles),
        tier_counts=tier_counts,
        weighted_confirmations=weighted_confirmations,
        official_bonus=official_bonus,
        language=language,
    )

    return CredibilityComputation(
        score=score,
        label=label,
        explanation=explanation,
        tier_counts=tier_counts,
        official_bonus=official_bonus,
        independent_source_count=len(deduped_by_source),
        article_count=len(sorted_articles),
    )


def _build_credibility_explanation(
    context_label: str,
    independent_source_count: int,
    article_count: int,
    tier_counts: dict[int, int],
    weighted_confirmations: float,
    official_bonus: float,
    language: LanguageCode,
) -> str:
    if is_french(language):
        context_label_fr = _translate_context_label(context_label=context_label, language=language)
        return (
            f"Pour ce contexte ({context_label_fr}), {independent_source_count} source(s) independante(s) "
            f"ont ete comptees sur {article_count} publication(s) apres deduplication. "
            f"Repartition des niveaux: T1={tier_counts[1]}, T2={tier_counts[2]}, T3={tier_counts[3]}. "
            f"Poids de confirmation ajuste par recence={weighted_confirmations:.2f}; "
            f"bonus source officielle={official_bonus:.1f}."
        )

    return (
        f"For this {context_label}, {independent_source_count} independent sources were counted from "
        f"{article_count} reports after deduplication. "
        f"Tier counts: T1={tier_counts[1]}, T2={tier_counts[2]}, T3={tier_counts[3]}. "
        f"Recency-adjusted confirmation weight={weighted_confirmations:.2f}; "
        f"official disclosure bonus={official_bonus:.1f}."
    )


def _translate_context_label(context_label: str, language: LanguageCode) -> str:
    if not is_french(language):
        return context_label

    mapping = {
        "event cluster": "cluster d'evenement",
        "article report": "rapport d'article",
        "market signal set": "ensemble de signaux de marche",
    }
    return mapping.get(context_label, context_label)
