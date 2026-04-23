import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.config import settings
from app.core.language import LanguageCode
from app.core.scoring import CredibilityComputation, compute_credibility
from app.models import (
    Article,
    ArticleCluster,
    ClusterContradictionScore,
    ClusterImpactScore,
    EventClusterHistory,
)
from app.services.analysis import ContradictionComputation, compute_contradiction
from app.services.intelligence.timeline_service import (
    TimelineSnapshotInput,
    TimelineSnapshotResult,
    record_cluster_snapshot,
)
from app.services.scoring.impact_service import ImpactComputation, compute_impact

logger = logging.getLogger(__name__)


@dataclass
class ClusterIntelligenceRecord:
    cluster_id: int
    topic: str
    article_count: int
    unique_source_count: int
    official_source_count: int
    credibility: CredibilityComputation
    impact: ImpactComputation
    contradiction: ContradictionComputation
    timeline_latest: EventClusterHistory | None
    timeline_previous: EventClusterHistory | None
    company_ids: set[int]
    company_names: set[str]
    latest_published_at: datetime


def compute_cluster_intelligence_map(
    session: Session,
    cluster_ids: list[int],
    *,
    language: LanguageCode = "en",
    snapshot_reason: str = "search",
) -> dict[int, ClusterIntelligenceRecord]:
    resolved_ids = sorted({cluster_id for cluster_id in cluster_ids if cluster_id})
    if not resolved_ids:
        return {}

    clusters = session.exec(
        select(ArticleCluster).where(ArticleCluster.id.in_(resolved_ids))
    ).all()
    cluster_by_id = {cluster.id: cluster for cluster in clusters if cluster.id is not None}

    cluster_articles = session.exec(
        select(Article)
        .options(
            selectinload(Article.source),
            selectinload(Article.company),
            selectinload(Article.cluster),
        )
        .where(Article.cluster_id.in_(resolved_ids))
    ).all()

    grouped_articles: dict[int, list[Article]] = {cluster_id: [] for cluster_id in resolved_ids}
    for article in cluster_articles:
        if article.cluster_id is not None:
            grouped_articles[article.cluster_id].append(article)

    intelligence_map: dict[int, ClusterIntelligenceRecord] = {}
    for cluster_id, articles in grouped_articles.items():
        cluster = cluster_by_id.get(cluster_id)
        if not cluster or not articles:
            continue

        credibility = compute_credibility(
            evidence_articles=articles,
            context_label="event cluster",
            language=language,
        )
        impact = (
            compute_impact(evidence_articles=articles, language=language)
            if settings.impact_scoring_enabled
            else _fallback_impact()
        )
        contradiction = (
            compute_contradiction(evidence_articles=articles, language=language)
            if settings.contradiction_analysis_enabled
            else _fallback_contradiction()
        )

        _upsert_impact_score(
            session=session,
            cluster_id=cluster_id,
            impact=impact,
        )
        _upsert_contradiction_score(
            session=session,
            cluster_id=cluster_id,
            contradiction=contradiction,
        )

        timeline_result: TimelineSnapshotResult | None = None
        if settings.timeline_snapshot_enabled:
            timeline_result = record_cluster_snapshot(
                session=session,
                snapshot_input=TimelineSnapshotInput(
                    cluster_id=cluster_id,
                    reason=snapshot_reason,
                    article_count=len(articles),
                    unique_source_count=len(
                        {article.source_id for article in articles if article.source_id}
                    ),
                    official_source_count=sum(
                        1
                        for article in articles
                        if article.source and article.source.is_official
                    ),
                    credibility_score=credibility.score,
                    credibility_label=credibility.label,
                    impact_score=impact.score,
                    impact_label=impact.label,
                    contradiction_score=contradiction.score,
                    contradiction_label=contradiction.label,
                    explanation=_build_timeline_explanation(
                        credibility=credibility,
                        impact=impact,
                        contradiction=contradiction,
                    ),
                ),
            )
            if timeline_result.turning_point:
                logger.info(
                    "event=cluster_turning_point_detected cluster_id=%s turning_point=%s",
                    cluster_id,
                    timeline_result.turning_point,
                )

        latest_published_at = max(
            (article.published_at for article in articles),
            default=datetime.now(timezone.utc),
        )
        company_ids = {article.company_id for article in articles if article.company_id}
        company_names = {
            article.company.name
            for article in articles
            if article.company and article.company.name
        }
        intelligence_map[cluster_id] = ClusterIntelligenceRecord(
            cluster_id=cluster_id,
            topic=cluster.topic,
            article_count=len(articles),
            unique_source_count=len({article.source_id for article in articles if article.source_id}),
            official_source_count=sum(
                1 for article in articles if article.source and article.source.is_official
            ),
            credibility=credibility,
            impact=impact,
            contradiction=contradiction,
            timeline_latest=timeline_result.snapshot if timeline_result else None,
            timeline_previous=timeline_result.previous if timeline_result else None,
            company_ids=company_ids,
            company_names=company_names,
            latest_published_at=latest_published_at,
        )

        logger.info(
            "event=cluster_intelligence_computed cluster_id=%s articles=%s sources=%s impact=%.2f contradiction=%.2f",
            cluster_id,
            len(articles),
            intelligence_map[cluster_id].unique_source_count,
            impact.score,
            contradiction.score,
        )

    return intelligence_map


def _upsert_impact_score(
    session: Session,
    cluster_id: int,
    impact: ImpactComputation,
) -> None:
    record = session.exec(
        select(ClusterImpactScore).where(ClusterImpactScore.cluster_id == cluster_id)
    ).first()
    if not record:
        record = ClusterImpactScore(cluster_id=cluster_id)
        session.add(record)

    record.score = impact.score
    record.label = impact.label
    record.explanation = impact.explanation
    record.event_type = impact.event_type
    record.event_type_signal = impact.event_type_signal
    record.prominence_signal = impact.prominence_signal
    record.affected_entities_signal = impact.affected_entities_signal
    record.severity_signal = impact.severity_signal
    record.official_signal = impact.official_signal
    record.systemic_signal = impact.systemic_signal
    record.recency_signal = impact.recency_signal


def _upsert_contradiction_score(
    session: Session,
    cluster_id: int,
    contradiction: ContradictionComputation,
) -> None:
    record = session.exec(
        select(ClusterContradictionScore).where(
            ClusterContradictionScore.cluster_id == cluster_id
        )
    ).first()
    if not record:
        record = ClusterContradictionScore(cluster_id=cluster_id)
        session.add(record)

    record.score = contradiction.score
    record.label = contradiction.label
    record.explanation = contradiction.explanation
    record.positive_claim_count = contradiction.positive_claim_count
    record.negative_claim_count = contradiction.negative_claim_count
    record.neutral_claim_count = contradiction.neutral_claim_count
    record.conflicting_source_count = contradiction.conflicting_source_count


def _fallback_impact() -> ImpactComputation:
    return ImpactComputation(
        score=0.0,
        label="Low",
        explanation="Impact scoring disabled by configuration.",
        event_type="general",
        event_type_signal=0.0,
        prominence_signal=0.0,
        affected_entities_signal=0.0,
        severity_signal=0.0,
        official_signal=0.0,
        systemic_signal=0.0,
        recency_signal=0.0,
    )


def _fallback_contradiction() -> ContradictionComputation:
    return ContradictionComputation(
        score=0.0,
        label="Low",
        explanation="Contradiction analysis disabled by configuration.",
        positive_claim_count=0,
        negative_claim_count=0,
        neutral_claim_count=0,
        conflicting_source_count=0,
    )


def _build_timeline_explanation(
    *,
    credibility: CredibilityComputation,
    impact: ImpactComputation,
    contradiction: ContradictionComputation,
) -> str:
    return (
        f"credibility={credibility.score:.2f} ({credibility.label}); "
        f"impact={impact.score:.2f} ({impact.label}); "
        f"contradiction={contradiction.score:.2f} ({contradiction.label})"
    )

