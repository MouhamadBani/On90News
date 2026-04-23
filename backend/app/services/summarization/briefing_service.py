import logging
from datetime import datetime, timezone

from app.core.language import normalize_language
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.scoring import compute_credibility
from app.models import Article, ArticleCluster
from app.services.search_service import execute_search
from app.services.summarization.base_summarizer import BaseSummarizer, BriefingContext
from app.services.summarization.evidence_builder import (
    EvidenceBuildResult,
    build_from_cluster_articles,
    build_from_search_results,
)
from app.services.summarization.summary_models import BriefRequest, BriefSummary, BriefingResponse

logger = logging.getLogger(__name__)


class DeterministicTemplateSummarizer(BaseSummarizer):
    summarizer_name = "deterministic-template-v1"

    def summarize(self, context: BriefingContext) -> BriefSummary:
        is_fr = context.language == "fr"
        evidence_count = len(context.evidence_items)
        independent_sources = context.source_breakdown.independent_sources
        latest_evidence_at = max((item.published_at for item in context.evidence_items), default=None)
        latest_evidence_label = (
            latest_evidence_at.strftime("%Y-%m-%d")
            if latest_evidence_at
            else ("pas d'horodatage de preuve" if is_fr else "no evidence timestamp")
        )

        if context.cluster_topic:
            headline = (
                f"{context.cluster_topic}: signal d'evenement, confiance {context.confidence_label}"
                if is_fr
                else f"{context.cluster_topic}: {context.confidence_label} confidence event signal"
            )
        elif context.query:
            headline = (
                f"{context.query}: signal avec confiance {context.confidence_label}"
                if is_fr
                else f"{context.query}: {context.confidence_label} confidence signal"
            )
        else:
            headline = (
                f"Briefing de preuves: confiance {context.confidence_label}"
                if is_fr
                else f"Evidence briefing: {context.confidence_label} confidence"
            )

        executive_summary = _localized_executive_summary(
            evidence_count=evidence_count,
            independent_sources=independent_sources,
            confidence_label=context.confidence_label,
            credibility_score=context.credibility_score,
            is_fr=is_fr,
        )

        key_signals: list[str] = []
        if context.cluster_topic:
            key_signals.append(
                f"Cluster d'evenement dominant: {context.cluster_topic}."
                if is_fr
                else f"Dominant event cluster: {context.cluster_topic}."
            )
        key_signals.append(_localized_independent_confirmation_line(context=context, is_fr=is_fr))
        key_signals.append(
            f"Date de publication la plus recente: {latest_evidence_label}."
            if is_fr
            else f"Most recent supporting report date: {latest_evidence_label}."
        )
        if context.source_breakdown.official_sources > 0:
            key_signals.append(
                (
                    f"Soutien de source officielle detecte dans "
                    f"{context.source_breakdown.official_sources} source(s) independante(s)."
                    if is_fr
                    else f"Official-source support detected in {context.source_breakdown.official_sources} "
                    "independent source(s)."
                )
            )
        else:
            key_signals.append(
                "Aucune confirmation officielle detectee dans les preuves selectionnees."
                if is_fr
                else "No official-source confirmation detected in selected evidence."
            )
        if context.evidence_items:
            top = context.evidence_items[0]
            key_signals.append(
                f"Preuve principale selon le rang: {top.source} - {top.title}"
                if is_fr
                else f"Top evidence item by rank: {top.source} - {top.title}"
            )
        key_signals = key_signals[:5]

        credibility_assessment = _localized_credibility_assessment(context=context, is_fr=is_fr)

        evidence_highlights = [
            (
                f"{item.source} ({item.published_at.strftime('%Y-%m-%d')}): {item.title}"
                if not is_fr
                else f"{item.source} ({item.published_at.strftime('%Y-%m-%d')}) : {item.title}"
            )
            for item in context.evidence_items[:4]
        ]

        uncertainty_note: str | None = None
        if context.weak_evidence and context.conflicting_evidence:
            uncertainty_note = (
                "Les preuves sont limitees et contiennent des signaux contradictoires. "
                "Traitez ce resultat comme une alerte de veille, pas comme une conclusion confirmee."
                if is_fr
                else "Evidence is limited and includes mixed directional signals. "
                "Treat this as a watchlist alert, not a confirmed conclusion."
            )
        elif context.weak_evidence:
            uncertainty_note = (
                "Le niveau de preuve est limite. Des confirmations independantes supplementaires "
                "sont recommandees avant decision."
                if is_fr
                else "Evidence depth is limited. Additional independent confirmations "
                "are recommended before acting."
            )
        elif context.conflicting_evidence:
            uncertainty_note = (
                "Les preuves de soutien presentent des signaux contradictoires "
                "entre les sources."
                if is_fr
                else "Supporting evidence contains conflicting directional signals "
                "across sources."
            )

        return BriefSummary(
            headline=headline,
            executive_summary=executive_summary,
            key_signals=key_signals,
            credibility_assessment=credibility_assessment,
            evidence_highlights=evidence_highlights,
            uncertainty_note=uncertainty_note,
        )


class BriefingService:
    def __init__(self, summarizer: BaseSummarizer | None = None) -> None:
        self.summarizer = summarizer or DeterministicTemplateSummarizer()

    def brief_query(self, session: Session, request: BriefRequest) -> BriefingResponse:
        language = normalize_language(request.lang)
        logger.info(
            "event=briefing_generation_started briefing_type=query query=%s company=%s ingest_fresh_data=%s",
            request.query,
            request.company,
            request.ingest_fresh_data,
        )

        search_response = execute_search(
            session=session,
            query_text=request.query,
            company_filter=request.company,
            limit=request.limit,
            ingest=request.ingest_fresh_data,
            language=language,
        )
        evidence_result = build_from_search_results(
            search_results=search_response.results,
            evidence_limit=request.evidence_limit,
            language=language,
        )

        cluster_score, cluster_label = _resolve_cluster_confidence(
            search_response=search_response,
            evidence_result=evidence_result,
        )
        generated_at = datetime.now(timezone.utc)
        context = BriefingContext(
            briefing_type="query",
            query=search_response.query,
            cluster_id=evidence_result.dominant_cluster_id,
            cluster_topic=evidence_result.dominant_cluster_topic,
            confidence_label=cluster_label,
            credibility_score=cluster_score,
            source_breakdown=evidence_result.source_breakdown,
            evidence_items=evidence_result.evidence_items,
            weak_evidence=evidence_result.weak_evidence,
            conflicting_evidence=evidence_result.conflicting_evidence,
            generated_at=generated_at,
            language=language,
        )
        summary = self.summarizer.summarize(context)
        _log_briefing_quality_signals(context=context)

        logger.info(
            "event=briefing_summary_generated briefing_type=query query=%s evidence_items=%s confidence=%s score=%.2f summarizer=%s",
            request.query,
            len(context.evidence_items),
            context.confidence_label,
            context.credibility_score,
            self.summarizer.summarizer_name,
        )

        return BriefingResponse(
            briefing_type=context.briefing_type,
            query=context.query,
            cluster_id=context.cluster_id,
            cluster_topic=context.cluster_topic,
            confidence_label=context.confidence_label,
            summary=summary,
            evidence_items=context.evidence_items,
            source_breakdown=context.source_breakdown,
            weak_evidence=context.weak_evidence,
            conflicting_evidence=context.conflicting_evidence,
            generated_at=context.generated_at,
        )

    def brief_cluster(
        self,
        session: Session,
        cluster_id: int,
        evidence_limit: int,
        query_context: str | None = None,
        language: str | None = None,
    ) -> BriefingResponse | None:
        resolved_language = normalize_language(language)
        logger.info(
            "event=briefing_generation_started briefing_type=cluster cluster_id=%s query_context=%s",
            cluster_id,
            query_context,
        )
        cluster = session.exec(
            select(ArticleCluster).where(ArticleCluster.id == cluster_id)
        ).first()
        if not cluster:
            return None

        articles = session.exec(
            select(Article)
            .options(
                selectinload(Article.source),
                selectinload(Article.company),
                selectinload(Article.cluster),
            )
            .where(Article.cluster_id == cluster_id)
        ).all()
        cluster_credibility = compute_credibility(
            evidence_articles=articles,
            context_label="event cluster",
            language=resolved_language,
        )
        evidence_result = build_from_cluster_articles(
            articles=articles,
            cluster_id=cluster_id,
            cluster_topic=cluster.topic,
            cluster_credibility_score=cluster_credibility.score,
            evidence_limit=evidence_limit,
            language=resolved_language,
        )

        generated_at = datetime.now(timezone.utc)
        context = BriefingContext(
            briefing_type="cluster",
            query=query_context,
            cluster_id=cluster_id,
            cluster_topic=cluster.topic,
            confidence_label=cluster_credibility.label,
            credibility_score=cluster_credibility.score,
            source_breakdown=evidence_result.source_breakdown,
            evidence_items=evidence_result.evidence_items,
            weak_evidence=evidence_result.weak_evidence,
            conflicting_evidence=evidence_result.conflicting_evidence,
            generated_at=generated_at,
            language=resolved_language,
        )
        summary = self.summarizer.summarize(context)
        _log_briefing_quality_signals(context=context)

        logger.info(
            "event=briefing_summary_generated briefing_type=cluster cluster_id=%s evidence_items=%s confidence=%s score=%.2f summarizer=%s",
            cluster_id,
            len(context.evidence_items),
            context.confidence_label,
            context.credibility_score,
            self.summarizer.summarizer_name,
        )

        return BriefingResponse(
            briefing_type=context.briefing_type,
            query=context.query,
            cluster_id=context.cluster_id,
            cluster_topic=context.cluster_topic,
            confidence_label=context.confidence_label,
            summary=summary,
            evidence_items=context.evidence_items,
            source_breakdown=context.source_breakdown,
            weak_evidence=context.weak_evidence,
            conflicting_evidence=context.conflicting_evidence,
            generated_at=context.generated_at,
        )


def _resolve_cluster_confidence(search_response, evidence_result: EvidenceBuildResult) -> tuple[float, str]:
    if evidence_result.dominant_cluster_id:
        for cluster_result in search_response.cluster_results:
            cluster = cluster_result.cluster
            if cluster.id == evidence_result.dominant_cluster_id:
                return cluster.credibility.score, cluster.credibility.label
    return evidence_result.credibility_score, evidence_result.confidence_label


def _localized_executive_summary(
    evidence_count: int,
    independent_sources: int,
    confidence_label: str,
    credibility_score: float,
    is_fr: bool,
) -> str:
    if is_fr:
        return (
            f"Le systeme a retenu {evidence_count} rapport(s) de soutien provenant de "
            f"{independent_sources} source(s) independante(s). "
            f"Le niveau de confiance actuel est {confidence_label} "
            f"({credibility_score:.2f}), base sur la qualite des sources, la recence "
            f"et le soutien de sources officielles."
        )
    return (
        f"The system selected {evidence_count} supporting reports from "
        f"{independent_sources} independent sources. "
        f"Current confidence is {confidence_label} "
        f"({credibility_score:.2f}) based on source-tier quality, recency, "
        f"and official-source support."
    )


def _localized_independent_confirmation_line(context: BriefingContext, is_fr: bool) -> str:
    if is_fr:
        return (
            "Confirmations independantes: "
            f"{context.source_breakdown.independent_sources} "
            f"(Niveau1={context.source_breakdown.tier_1}, "
            f"Niveau2={context.source_breakdown.tier_2}, "
            f"Niveau3={context.source_breakdown.tier_3})."
        )
    return (
        "Independent confirmations: "
        f"{context.source_breakdown.independent_sources} "
        f"(Tier1={context.source_breakdown.tier_1}, "
        f"Tier2={context.source_breakdown.tier_2}, "
        f"Tier3={context.source_breakdown.tier_3})."
    )


def _localized_credibility_assessment(context: BriefingContext, is_fr: bool) -> str:
    if is_fr:
        return (
            f"Confiance={context.confidence_label} ({context.credibility_score:.2f}). "
            f"Repartition des niveaux: N1={context.source_breakdown.tier_1}, "
            f"N2={context.source_breakdown.tier_2}, "
            f"N3={context.source_breakdown.tier_3}. "
            f"Sources independantes={context.source_breakdown.independent_sources}; "
            f"sources officielles={context.source_breakdown.official_sources}."
        )
    return (
        f"Confidence={context.confidence_label} ({context.credibility_score:.2f}). "
        f"Tier source mix: T1={context.source_breakdown.tier_1}, "
        f"T2={context.source_breakdown.tier_2}, "
        f"T3={context.source_breakdown.tier_3}. "
        f"Independent sources={context.source_breakdown.independent_sources}; "
        f"official sources={context.source_breakdown.official_sources}."
    )


def _log_briefing_quality_signals(context: BriefingContext) -> None:
    if context.weak_evidence:
        logger.warning(
            "event=briefing_weak_evidence_detected briefing_type=%s query=%s cluster_id=%s independent_sources=%s evidence_items=%s",
            context.briefing_type,
            context.query,
            context.cluster_id,
            context.source_breakdown.independent_sources,
            len(context.evidence_items),
        )
    if context.conflicting_evidence:
        logger.warning(
            "event=briefing_conflicting_evidence_detected briefing_type=%s query=%s cluster_id=%s evidence_items=%s",
            context.briefing_type,
            context.query,
            context.cluster_id,
            len(context.evidence_items),
        )
