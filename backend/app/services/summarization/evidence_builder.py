import logging
from dataclasses import dataclass
from datetime import datetime

from app.core.language import LanguageCode, is_french
from app.core.scoring import score_label
from app.core.text import normalize_text
from app.models import Article
from app.services.summarization.summary_models import EvidenceItem, SourceBreakdown

logger = logging.getLogger(__name__)

POSITIVE_TERMS = {
    "beat",
    "growth",
    "strong",
    "upside",
    "improved",
    "upgrade",
    "outperform",
}
NEGATIVE_TERMS = {
    "risk",
    "delay",
    "lawsuit",
    "decline",
    "weak",
    "downgrade",
    "concern",
    "exposure",
    "shortfall",
}


@dataclass
class EvidenceBuildResult:
    evidence_items: list[EvidenceItem]
    source_breakdown: SourceBreakdown
    confidence_label: str
    credibility_score: float
    weak_evidence: bool
    conflicting_evidence: bool
    dominant_cluster_id: int | None
    dominant_cluster_topic: str | None


def build_from_search_results(
    search_results: list,
    evidence_limit: int,
    language: LanguageCode = "en",
) -> EvidenceBuildResult:
    ranked = sorted(
        search_results,
        key=lambda item: (
            item.ranking_score if item.ranking_score is not None else 0.0,
            item.published_at,
        ),
        reverse=True,
    )
    selected = ranked[:evidence_limit]
    evidence_items = [_to_evidence_item_from_search(item, language=language) for item in selected]
    return _finalize_evidence(
        evidence_items=evidence_items,
        confidence_hint_scores=[
            item.cluster.credibility.score if item.cluster else item.credibility.score
            for item in selected
        ],
    )


def build_from_cluster_articles(
    articles: list[Article],
    cluster_id: int,
    cluster_topic: str,
    cluster_credibility_score: float,
    evidence_limit: int,
    language: LanguageCode = "en",
) -> EvidenceBuildResult:
    ranked_articles = sorted(articles, key=lambda item: item.published_at, reverse=True)
    selected = ranked_articles[:evidence_limit]
    evidence_items = [_to_evidence_item_from_article(item, language=language) for item in selected]
    build_result = _finalize_evidence(
        evidence_items=evidence_items,
        confidence_hint_scores=[cluster_credibility_score for _ in selected] or [cluster_credibility_score],
    )
    return EvidenceBuildResult(
        evidence_items=build_result.evidence_items,
        source_breakdown=build_result.source_breakdown,
        confidence_label=build_result.confidence_label,
        credibility_score=cluster_credibility_score,
        weak_evidence=build_result.weak_evidence,
        conflicting_evidence=build_result.conflicting_evidence,
        dominant_cluster_id=cluster_id,
        dominant_cluster_topic=cluster_topic,
    )


def _finalize_evidence(
    evidence_items: list[EvidenceItem],
    confidence_hint_scores: list[float],
) -> EvidenceBuildResult:
    source_breakdown = _compute_source_breakdown(evidence_items)
    cluster_id, cluster_topic = _dominant_cluster(evidence_items)
    credibility_score = round(
        sum(confidence_hint_scores) / max(len(confidence_hint_scores), 1),
        2,
    )
    confidence_label = score_label(credibility_score)
    weak_evidence = _is_weak_evidence(
        source_breakdown=source_breakdown,
        confidence_score=credibility_score,
    )
    conflicting_evidence = _detect_conflicting_evidence(evidence_items=evidence_items)

    logger.info(
        "event=evidence_items_selected total=%s independent_sources=%s confidence_score=%.2f weak=%s conflicting=%s",
        len(evidence_items),
        source_breakdown.independent_sources,
        credibility_score,
        weak_evidence,
        conflicting_evidence,
    )
    if weak_evidence:
        logger.warning(
            "event=weak_evidence_detected independent_sources=%s total_evidence_items=%s confidence_score=%.2f",
            source_breakdown.independent_sources,
            source_breakdown.total_evidence_items,
            credibility_score,
        )
    if conflicting_evidence:
        logger.warning(
            "event=conflicting_evidence_detected total_evidence_items=%s",
            source_breakdown.total_evidence_items,
        )
    return EvidenceBuildResult(
        evidence_items=evidence_items,
        source_breakdown=source_breakdown,
        confidence_label=confidence_label,
        credibility_score=credibility_score,
        weak_evidence=weak_evidence,
        conflicting_evidence=conflicting_evidence,
        dominant_cluster_id=cluster_id,
        dominant_cluster_topic=cluster_topic,
    )


def _to_evidence_item_from_search(item, language: LanguageCode) -> EvidenceItem:
    matched_reason_parts: list[str] = []
    if item.matched_fields:
        prefix = "Champs correspondants: " if is_french(language) else "Matched fields: "
        matched_reason_parts.append(prefix + ", ".join(item.matched_fields))
    if item.ranking_explanation:
        prefix = "Classement: " if is_french(language) else "Ranking: "
        matched_reason_parts.append(prefix + item.ranking_explanation)
    matched_reason = " | ".join(matched_reason_parts) or (
        "Recupere par classement hybride."
        if is_french(language)
        else "Retrieved by hybrid ranking."
    )

    snippet = _build_snippet(
        text=item.summary or item.credibility.explanation,
        max_chars=240,
    )
    return EvidenceItem(
        article_id=item.id,
        title=item.title,
        source=item.source.name,
        source_tier=item.source.tier,
        is_official_source=item.source.is_official,
        published_at=item.published_at,
        url=item.url,
        cluster_id=(item.cluster.id if item.cluster else None),
        cluster_topic=item.cluster_topic,
        credibility_score=item.credibility.score,
        ranking_score=item.ranking_score,
        matched_reason=matched_reason,
        snippet=snippet,
    )


def _to_evidence_item_from_article(article: Article, language: LanguageCode) -> EvidenceItem:
    snippet = _build_snippet(
        text=article.summary or article.normalized_text or article.title,
        max_chars=240,
    )
    cluster_topic = article.cluster.topic if article.cluster else None
    source = article.source.name if article.source else (
        "Source inconnue" if is_french(language) else "Unknown Source"
    )
    source_tier = article.source.tier if article.source else 3
    is_official = bool(article.source and article.source.is_official)

    return EvidenceItem(
        article_id=article.id or 0,
        title=article.title,
        source=source,
        source_tier=source_tier,
        is_official_source=is_official,
        published_at=article.published_at,
        url=article.url,
        cluster_id=article.cluster_id,
        cluster_topic=cluster_topic,
        credibility_score=0.0,
        ranking_score=None,
        matched_reason=(
            "Preuve du cluster selectionnee par recence et qualite des sources."
            if is_french(language)
            else "Cluster evidence selected by recency and source quality."
        ),
        snippet=snippet,
    )


def _compute_source_breakdown(evidence_items: list[EvidenceItem]) -> SourceBreakdown:
    unique_sources: dict[str, EvidenceItem] = {}
    for item in evidence_items:
        source_key = normalize_text(item.source)
        existing = unique_sources.get(source_key)
        if not existing:
            unique_sources[source_key] = item
            continue
        if item.published_at > existing.published_at:
            unique_sources[source_key] = item

    tier_1 = sum(1 for item in unique_sources.values() if item.source_tier == 1)
    tier_2 = sum(1 for item in unique_sources.values() if item.source_tier == 2)
    tier_3 = sum(1 for item in unique_sources.values() if item.source_tier not in {1, 2})
    official_sources = sum(1 for item in unique_sources.values() if item.is_official_source)

    return SourceBreakdown(
        tier_1=tier_1,
        tier_2=tier_2,
        tier_3=tier_3,
        independent_sources=len(unique_sources),
        official_sources=official_sources,
        total_evidence_items=len(evidence_items),
    )


def _dominant_cluster(evidence_items: list[EvidenceItem]) -> tuple[int | None, str | None]:
    cluster_scores: dict[tuple[int, str], float] = {}
    for item in evidence_items:
        if item.cluster_id is None or not item.cluster_topic:
            continue
        key = (item.cluster_id, item.cluster_topic)
        cluster_scores[key] = cluster_scores.get(key, 0.0) + (
            item.ranking_score if item.ranking_score is not None else 0.0
        ) + 1.0

    if not cluster_scores:
        return None, None
    dominant_key = max(cluster_scores.items(), key=lambda entry: entry[1])[0]
    return dominant_key[0], dominant_key[1]


def _is_weak_evidence(source_breakdown: SourceBreakdown, confidence_score: float) -> bool:
    if source_breakdown.independent_sources < 2:
        return True
    if source_breakdown.total_evidence_items < 3:
        return True
    return confidence_score < 2.0


def _detect_conflicting_evidence(evidence_items: list[EvidenceItem]) -> bool:
    positive_hits = 0
    negative_hits = 0
    for item in evidence_items:
        haystack = normalize_text(f"{item.title} {item.snippet or ''}")
        if any(term in haystack for term in POSITIVE_TERMS):
            positive_hits += 1
        if any(term in haystack for term in NEGATIVE_TERMS):
            negative_hits += 1
    return positive_hits > 0 and negative_hits > 0


def _build_snippet(text: str | None, max_chars: int) -> str | None:
    if not text:
        return None
    cleaned = " ".join(text.strip().split())
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."
