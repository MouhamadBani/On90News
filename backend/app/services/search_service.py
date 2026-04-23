import logging
import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import func, or_
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.language import LanguageCode, is_french, normalize_language
from app.core.schemas import (
    AlertOut,
    ArticleListResponse,
    ArticleOut,
    ClusterResultOut,
    ClusterOut,
    CompanyRiskDimensionsOut,
    CompanyRiskOut,
    CompanyUniversePreviewOut,
    CompanyOut,
    ContradictionOut,
    CredibilityOut,
    ImpactOut,
    MarketSnapshotOut,
    QueryUnderstandingOut,
    RetrievalDiagnosticsOut,
    SearchResponse,
    SourceOut,
    TimelinePointOut,
)
from app.core.scoring import CredibilityComputation, compute_credibility, score_label
from app.core.text import normalize_text, tokenize_keywords
from app.models import Article, AlertEvent, ArticleCluster, Company, CredibilityScore, Query
from app.services.intelligence import (
    ClusterIntelligenceRecord,
    CompanyRiskComputation,
    compute_cluster_intelligence_map,
    compute_company_risks,
    evaluate_alerts_for_clusters,
)
from app.services.ingestion_service import ingest_articles_for_query
from app.services.query.query_parser import parse_query
from app.services.retrieval.hybrid_retriever import (
    HybridRetriever,
    RankedArticleMatch,
    RankedClusterMatch,
)

logger = logging.getLogger(__name__)

MAX_INGESTION_QUERY_VARIANTS = 5
INGESTION_QUERY_EXPANSIONS: dict[str, tuple[str, ...]] = {
    "ceo": ("chief executive officer", "executive leadership", "leadership change"),
    "cfo": ("chief financial officer", "finance leadership", "leadership change"),
    "earnings": ("quarterly results", "guidance update"),
    "layoff": ("workforce reduction", "job cuts"),
    "merger": ("acquisition", "m and a"),
}


@dataclass
class ClusterContext:
    cluster: ArticleCluster
    articles: list[Article]
    credibility: CredibilityComputation
    unique_source_count: int


def _apply_filters(statement, keyword: str | None, company_filter: str | None):
    if keyword and keyword.strip():
        token_filters = []
        for token in tokenize_keywords(keyword):
            like_value = f"%{token}%"
            token_filters.extend(
                [
                    Article.title.ilike(like_value),
                    Article.normalized_title.ilike(like_value),
                    Article.normalized_text.ilike(like_value),
                    Article.summary.ilike(like_value),
                    Company.name.ilike(like_value),
                    ArticleCluster.topic.ilike(like_value),
                ]
            )
        if token_filters:
            statement = statement.where(or_(*token_filters))

    if company_filter and company_filter.strip():
        statement = statement.where(Company.name.ilike(f"%{company_filter.strip()}%"))

    return statement


def _expand_query_terms_for_ingestion(raw_query: str) -> list[str]:
    tokens = tokenize_keywords(raw_query)
    expansions: list[str] = []
    seen: set[str] = set()

    for token in tokens:
        for expanded in INGESTION_QUERY_EXPANSIONS.get(token, ()):
            normalized = normalize_text(expanded)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            expansions.append(expanded)

    return expansions


def _build_ingestion_queries(
    query_text: str,
    company_filter: str | None,
) -> list[str]:
    base = query_text.strip()
    company = company_filter.strip() if company_filter else ""

    candidates: list[str] = []
    seen: set[str] = set()

    def add(value: str) -> None:
        cleaned = value.strip()
        normalized = normalize_text(cleaned)
        if not cleaned or not normalized or normalized in seen:
            return
        seen.add(normalized)
        candidates.append(cleaned)

    add(base)
    if company:
        add(f"{company} {base}")
        add(f"\"{company}\" {base}")

    for expanded in _expand_query_terms_for_ingestion(base):
        add(expanded)
        if company:
            add(f"{company} {expanded}")

    return candidates[:MAX_INGESTION_QUERY_VARIANTS]


def _query_total(session: Session, keyword: str | None, company_filter: str | None) -> int:
    count_statement = (
        select(func.count(Article.id))
        .join(Company, Company.id == Article.company_id)
        .outerjoin(ArticleCluster, ArticleCluster.id == Article.cluster_id)
    )
    count_statement = _apply_filters(count_statement, keyword, company_filter)
    return int(session.exec(count_statement).one())


def _query_articles(
    session: Session,
    keyword: str | None,
    company_filter: str | None,
    limit: int,
    offset: int,
) -> list[Article]:
    statement = (
        select(Article)
        .options(
            selectinload(Article.source),
            selectinload(Article.company),
            selectinload(Article.cluster),
            selectinload(Article.credibility_score),
        )
        .join(Company, Company.id == Article.company_id)
        .outerjoin(ArticleCluster, ArticleCluster.id == Article.cluster_id)
        .order_by(Article.published_at.desc())
        .offset(offset)
        .limit(limit)
    )
    statement = _apply_filters(statement, keyword, company_filter)
    return list(session.exec(statement).all())


def _build_cluster_context_map(
    session: Session,
    articles: Iterable[Article],
    language: LanguageCode = "en",
) -> dict[int, ClusterContext]:
    cluster_ids = sorted({article.cluster_id for article in articles if article.cluster_id})
    if not cluster_ids:
        return {}

    clusters = session.exec(
        select(ArticleCluster).where(ArticleCluster.id.in_(cluster_ids))
    ).all()
    clusters_by_id = {cluster.id: cluster for cluster in clusters if cluster.id is not None}

    cluster_articles = session.exec(
        select(Article)
        .options(selectinload(Article.source))
        .where(Article.cluster_id.in_(cluster_ids))
    ).all()

    grouped_articles: dict[int, list[Article]] = {}
    for cluster_id in cluster_ids:
        grouped_articles[cluster_id] = []
    for item in cluster_articles:
        if item.cluster_id is not None:
            grouped_articles[item.cluster_id].append(item)

    context_map: dict[int, ClusterContext] = {}
    for cluster_id, cluster_items in grouped_articles.items():
        if not cluster_items:
            continue
        computation = compute_credibility(
            cluster_items,
            context_label="event cluster",
            language=language,
        )
        unique_sources = len({item.source_id for item in cluster_items if item.source_id})
        logger.info(
            "event=cluster_source_independence cluster_id=%s unique_sources=%s article_count=%s",
            cluster_id,
            unique_sources,
            len(cluster_items),
        )
        cluster = clusters_by_id.get(cluster_id)
        if not cluster:
            continue
        context_map[cluster_id] = ClusterContext(
            cluster=cluster,
            articles=cluster_items,
            credibility=computation,
            unique_source_count=unique_sources,
        )

    return context_map


def _persist_credibility_score(
    session: Session,
    article_id: int,
    computation: CredibilityComputation,
) -> None:
    existing = session.exec(
        select(CredibilityScore).where(CredibilityScore.article_id == article_id)
    ).first()

    if existing:
        existing.score = computation.score
        existing.label = computation.label
        existing.explanation = computation.explanation
        existing.tier1_count = computation.tier_counts[1]
        existing.tier2_count = computation.tier_counts[2]
        existing.tier3_count = computation.tier_counts[3]
        existing.official_bonus = computation.official_bonus
        return

    session.add(
        CredibilityScore(
            article_id=article_id,
            score=computation.score,
            label=computation.label,
            explanation=computation.explanation,
            tier1_count=computation.tier_counts[1],
            tier2_count=computation.tier_counts[2],
            tier3_count=computation.tier_counts[3],
            official_bonus=computation.official_bonus,
        )
    )


def _serialize_credibility(computation: CredibilityComputation) -> CredibilityOut:
    return CredibilityOut(
        score=computation.score,
        label=computation.label,
        explanation=computation.explanation,
        tier_breakdown={
            "tier_1": computation.tier_counts[1],
            "tier_2": computation.tier_counts[2],
            "tier_3": computation.tier_counts[3],
        },
        official_bonus=computation.official_bonus,
        independent_source_count=computation.independent_source_count,
        article_count=computation.article_count,
    )


def _serialize_cluster(cluster_context: ClusterContext) -> ClusterOut:
    return _serialize_cluster_with_intelligence(
        cluster_context=cluster_context,
        cluster_intelligence=None,
    )


def _serialize_cluster_with_intelligence(
    cluster_context: ClusterContext,
    cluster_intelligence: ClusterIntelligenceRecord | None,
) -> ClusterOut:
    return ClusterOut(
        id=cluster_context.cluster.id or 0,
        topic=cluster_context.cluster.topic,
        summary=cluster_context.cluster.summary,
        article_count=len(cluster_context.articles),
        unique_source_count=cluster_context.unique_source_count,
        credibility=_serialize_credibility(cluster_context.credibility),
        impact=(
            _serialize_impact(cluster_intelligence) if cluster_intelligence else None
        ),
        contradiction=(
            _serialize_contradiction(cluster_intelligence)
            if cluster_intelligence
            else None
        ),
        timeline_latest=(
            _serialize_timeline_point(cluster_intelligence.timeline_latest)
            if cluster_intelligence and cluster_intelligence.timeline_latest
            else None
        ),
    )


def _serialize_company(company: Company) -> CompanyOut:
    return CompanyOut(
        id=company.id or 0,
        name=company.name,
        ticker=company.ticker,
    )


def _serialize_article(
    article: Article,
    article_credibility: CredibilityComputation,
    cluster_context: ClusterContext | None,
    cluster_intelligence: ClusterIntelligenceRecord | None = None,
    ranking_score: float | None = None,
    ranking_explanation: str | None = None,
    matched_fields: list[str] | None = None,
) -> ArticleOut:
    cluster_payload = (
        _serialize_cluster_with_intelligence(
            cluster_context=cluster_context,
            cluster_intelligence=cluster_intelligence,
        )
        if cluster_context
        else None
    )
    return ArticleOut(
        id=article.id,
        title=article.title,
        url=article.url,
        summary=article.summary,
        published_at=article.published_at,
        ingested_at=article.ingested_at,
        source=SourceOut(
            id=article.source.id,
            name=article.source.name,
            tier=article.source.tier,
            is_official=article.source.is_official,
            domain=article.source.domain,
        ),
        company=_serialize_company(article.company),
        cluster_topic=(
            cluster_payload.topic
            if cluster_payload
            else (article.cluster.topic if article.cluster else None)
        ),
        cluster=cluster_payload,
        credibility=_serialize_credibility(article_credibility),
        ranking_score=ranking_score,
        ranking_explanation=ranking_explanation,
        matched_fields=matched_fields or [],
    )


def _serialize_cluster_result(cluster_match: RankedClusterMatch) -> ClusterResultOut:
    return _serialize_cluster_result_with_intelligence(
        cluster_match=cluster_match,
        cluster_intelligence=None,
    )


def _serialize_cluster_result_with_intelligence(
    cluster_match: RankedClusterMatch,
    cluster_intelligence: ClusterIntelligenceRecord | None,
) -> ClusterResultOut:
    cluster_context = cluster_match.cluster_context
    return ClusterResultOut(
        cluster=_serialize_cluster_with_intelligence(
            cluster_context=cluster_context,
            cluster_intelligence=cluster_intelligence,
        ),
        ranking_score=cluster_match.ranking_score,
        ranking_explanation=cluster_match.ranking_explanation,
        matched_fields=cluster_match.matched_fields,
    )


def _serialize_impact(cluster_intelligence: ClusterIntelligenceRecord) -> ImpactOut:
    impact = cluster_intelligence.impact
    return ImpactOut(
        score=impact.score,
        label=impact.label,
        explanation=impact.explanation,
        event_type=impact.event_type,
        factors={
            "event_type": impact.event_type_signal,
            "prominence": impact.prominence_signal,
            "affected_entities": impact.affected_entities_signal,
            "severity": impact.severity_signal,
            "official": impact.official_signal,
            "systemic": impact.systemic_signal,
            "recency": impact.recency_signal,
        },
    )


def _serialize_contradiction(
    cluster_intelligence: ClusterIntelligenceRecord,
) -> ContradictionOut:
    contradiction = cluster_intelligence.contradiction
    return ContradictionOut(
        score=contradiction.score,
        label=contradiction.label,
        explanation=contradiction.explanation,
        stance_breakdown={
            "positive": contradiction.positive_claim_count,
            "negative": contradiction.negative_claim_count,
            "neutral": contradiction.neutral_claim_count,
        },
        conflicting_source_count=contradiction.conflicting_source_count,
    )


def _serialize_timeline_point(history) -> TimelinePointOut:
    return TimelinePointOut(
        id=history.id or 0,
        snapshot_at=history.snapshot_at,
        reason=history.reason,
        article_count=history.article_count,
        unique_source_count=history.unique_source_count,
        official_source_count=history.official_source_count,
        credibility_score=history.credibility_score,
        credibility_label=history.credibility_label,
        impact_score=history.impact_score,
        impact_label=history.impact_label,
        contradiction_score=history.contradiction_score,
        contradiction_label=history.contradiction_label,
        turning_point=history.turning_point,
        explanation=history.explanation,
    )


def _serialize_company_risk(
    computation: CompanyRiskComputation,
) -> CompanyRiskOut:
    return CompanyRiskOut(
        company=CompanyOut(
            id=computation.company_id,
            name=computation.company_name,
            ticker=computation.company_ticker,
        ),
        score=computation.overall_score,
        label=computation.label,
        dimensions=CompanyRiskDimensionsOut(
            operational=computation.operational_risk,
            financial=computation.financial_risk,
            regulatory=computation.regulatory_risk,
            reputational=computation.reputational_risk,
        ),
        evidence_cluster_count=computation.evidence_cluster_count,
        explanation=computation.explanation,
        snapshot_at=computation.snapshot_at,
        window_hours=computation.window_hours,
        delta=computation.delta,
    )


def _serialize_alert(alert: AlertEvent) -> AlertOut:
    payload = None
    if alert.payload_json:
        try:
            payload = json.loads(alert.payload_json)
        except json.JSONDecodeError:
            payload = None
    return AlertOut(
        id=alert.id or 0,
        watchlist_id=alert.watchlist_id,
        company_id=alert.company_id,
        cluster_id=alert.cluster_id,
        alert_type=alert.alert_type,
        severity=alert.severity,
        title=alert.title,
        message=alert.message,
        payload=payload,
        triggered_at=alert.triggered_at,
        is_read=alert.is_read,
    )


def _build_company_universe_preview(
    session: Session,
    display_limit: int = 24,
    language: LanguageCode = "en",
) -> CompanyUniversePreviewOut:
    total_companies = int(session.exec(select(func.count(Company.id))).one())
    companies = session.exec(select(Company).order_by(Company.name.asc()).limit(display_limit)).all()

    return CompanyUniversePreviewOut(
        total_companies=total_companies,
        displayed_companies=len(companies),
        companies=[_serialize_company(company) for company in companies],
        note=_localized_company_universe_note(language=language),
    )


def _build_market_snapshot(
    session: Session,
    query_text: str,
    ranked_articles: list[RankedArticleMatch],
    language: LanguageCode = "en",
) -> MarketSnapshotOut:
    if not ranked_articles:
        fallback_companies = session.exec(
            select(Company).order_by(Company.name.asc()).limit(8)
        ).all()
        total_companies = int(session.exec(select(func.count(Company.id))).one())
        return MarketSnapshotOut(
            title=_localized_market_title(language=language),
            summary=_localized_market_empty_summary(
                query_text=query_text,
                total_companies=total_companies,
                language=language,
            ),
            credibility_score=0.0,
            confidence_label="Low",
            total_articles=0,
            unique_companies=0,
            independent_sources=0,
            top_companies=[_serialize_company(company) for company in fallback_companies],
            explanation=_localized_market_empty_explanation(language=language),
            generated_at=datetime.now(timezone.utc),
        )

    evidence_articles = [item.article for item in ranked_articles]
    market_credibility = compute_credibility(
        evidence_articles,
        context_label="market signal set",
        language=language,
    )

    company_counts: Counter[str] = Counter()
    company_rank_signal: dict[str, float] = {}
    company_lookup: dict[str, Company] = {}
    for item in ranked_articles:
        company_name = item.article.company.name
        company_counts[company_name] += 1
        best_rank = company_rank_signal.get(company_name, 0.0)
        company_rank_signal[company_name] = max(best_rank, item.ranking_score)
        company_lookup[company_name] = item.article.company

    ranked_company_names = sorted(
        company_counts.keys(),
        key=lambda name: (-company_counts[name], -company_rank_signal[name], name),
    )
    top_companies = [
        _serialize_company(company_lookup[name]) for name in ranked_company_names[:8]
    ]

    market_score = market_credibility.score
    confidence_label = score_label(market_score)
    independent_sources = len({item.article.source_id for item in ranked_articles})
    unique_companies = len({item.article.company_id for item in ranked_articles})
    total_articles = len(ranked_articles)

    summary = _localized_market_summary(
        total_articles=total_articles,
        unique_companies=unique_companies,
        independent_sources=independent_sources,
        language=language,
    )
    explanation = _localized_market_explanation(
        credibility_explanation=market_credibility.explanation,
        language=language,
    )

    return MarketSnapshotOut(
        title=_localized_market_title(language=language),
        summary=summary,
        credibility_score=market_score,
        confidence_label=confidence_label,
        total_articles=total_articles,
        unique_companies=unique_companies,
        independent_sources=independent_sources,
        top_companies=top_companies,
        explanation=explanation,
        generated_at=datetime.now(timezone.utc),
    )


def _localized_market_title(language: LanguageCode) -> str:
    if is_french(language):
        return "Apercu du marche boursier mondial"
    return "Global Stock Market Snapshot"


def _localized_market_empty_summary(
    query_text: str,
    total_companies: int,
    language: LanguageCode,
) -> str:
    if is_french(language):
        return (
            f"Aucun article lie au marche n'a correspondu a '{query_text.strip()}'. "
            f"La plateforme indexe actuellement {total_companies} entreprises."
        )
    return (
        f"No market-linked articles matched '{query_text.strip()}'. "
        f"The platform currently indexes {total_companies} companies for coverage."
    )


def _localized_market_empty_explanation(language: LanguageCode) -> str:
    if is_french(language):
        return (
            "Aucun ensemble de preuves n'a encore ete recupere pour cette requete, "
            "la confiance est donc consideree comme faible. "
            "Essayez des termes plus larges (par exemple: 'marche boursier mondial')."
        )
    return (
        "No evidence set was retrieved for this query yet, so confidence is marked Low. "
        "Run broader terms (for example: 'global stock market') for immediate market coverage."
    )


def _localized_market_summary(
    total_articles: int,
    unique_companies: int,
    independent_sources: int,
    language: LanguageCode,
) -> str:
    if is_french(language):
        return (
            f"{total_articles} rapport(s) de marche classes, couvrant {unique_companies} entreprise(s), "
            f"provenant de {independent_sources} source(s) independante(s)."
        )
    return (
        f"{total_articles} ranked market reports across {unique_companies} companies "
        f"from {independent_sources} independent sources."
    )


def _localized_market_explanation(
    credibility_explanation: str,
    language: LanguageCode,
) -> str:
    if is_french(language):
        return (
            f"{credibility_explanation} "
            "Cet apercu du marche est affiche en premier pour donner un contexte global avant le detail par entreprise."
        )
    return (
        f"{credibility_explanation} "
        "This market snapshot is pinned first to provide an at-a-glance context before company-level cards."
    )


def _localized_company_universe_note(language: LanguageCode) -> str:
    if is_french(language):
        return (
            "L'univers inclut des entreprises cotees mondiales (large et mid cap). "
            "Utilisez /companies pour la pagination et le filtrage complets."
        )
    return (
        "Universe includes globally listed large and mid-cap issuers. "
        "Use /companies for full pagination and filtering."
    )


def list_articles_with_scores(
    session: Session,
    keyword: str | None,
    company_filter: str | None,
    limit: int,
    offset: int,
    persist_scores: bool,
    language: LanguageCode = "en",
) -> ArticleListResponse:
    total = _query_total(session, keyword=keyword, company_filter=company_filter)
    articles = _query_articles(
        session=session,
        keyword=keyword,
        company_filter=company_filter,
        limit=limit,
        offset=offset,
    )
    cluster_map = _build_cluster_context_map(
        session=session,
        articles=articles,
        language=language,
    )

    results: list[ArticleOut] = []
    for article in articles:
        article_credibility = compute_credibility(
            [article],
            context_label="article report",
            language=language,
        )
        if persist_scores and article.id is not None:
            _persist_credibility_score(session, article.id, article_credibility)

        cluster_context = cluster_map.get(article.cluster_id) if article.cluster_id else None
        results.append(
            _serialize_article(
                article=article,
                article_credibility=article_credibility,
                cluster_context=cluster_context,
            )
        )

    return ArticleListResponse(total_results=total, results=results)


def get_article_by_id_with_score(session: Session, article_id: int) -> ArticleOut | None:
    article = session.exec(
        select(Article)
        .options(
            selectinload(Article.source),
            selectinload(Article.company),
            selectinload(Article.cluster),
        )
        .where(Article.id == article_id)
    ).first()
    if not article:
        return None

    cluster_map = _build_cluster_context_map(
        session=session,
        articles=[article],
        language="en",
    )
    cluster_context = cluster_map.get(article.cluster_id) if article.cluster_id else None
    article_credibility = compute_credibility(
        [article],
        context_label="article report",
        language="en",
    )
    return _serialize_article(
        article=article,
        article_credibility=article_credibility,
        cluster_context=cluster_context,
    )


def execute_search(
    session: Session,
    query_text: str,
    company_filter: str | None,
    limit: int,
    ingest: bool = True,
    language: LanguageCode = "en",
) -> SearchResponse:
    language = normalize_language(language)
    base_companies = session.exec(select(Company)).all()
    initial_parsed_query = parse_query(raw_query=query_text, companies=base_companies)
    normalized_company = (
        company_filter.strip()
        if company_filter and company_filter.strip()
        else initial_parsed_query.company
    )

    if ingest:
        ingestion_queries = _build_ingestion_queries(
            query_text=query_text,
            company_filter=normalized_company,
        )
        total_fetched = 0
        total_stored = 0
        total_duplicates = 0
        total_normalized = 0
        for ingestion_query in ingestion_queries:
            ingestion_result = ingest_articles_for_query(session=session, query=ingestion_query)
            total_fetched += ingestion_result.fetched_count
            total_normalized += ingestion_result.normalized_count
            total_stored += ingestion_result.stored_count
            total_duplicates += ingestion_result.duplicates_skipped

        logger.info(
            "event=search_ingestion_summary query=%s variants=%s fetched=%s normalized=%s stored=%s duplicates_skipped=%s",
            query_text,
            ingestion_queries,
            total_fetched,
            total_normalized,
            total_stored,
            total_duplicates,
        )
    else:
        logger.info("event=search_ingestion_skipped query=%s", query_text)

    companies = session.exec(select(Company)).all()
    parsed_query = parse_query(raw_query=query_text, companies=companies)
    normalized_query = parsed_query.normalized_query

    hybrid_retriever = HybridRetriever()
    retrieval_result = hybrid_retriever.retrieve(
        session=session,
        parsed_query=parsed_query,
        limit=limit,
        company_filter=normalized_company,
        language=language,
    )

    if not retrieval_result.ranked_articles and normalized_company:
        fallback_parsed_query = parse_query(raw_query=normalized_company, companies=companies)
        fallback_retrieval = hybrid_retriever.retrieve(
            session=session,
            parsed_query=fallback_parsed_query,
            limit=limit,
            company_filter=normalized_company,
            language=language,
        )
        if fallback_retrieval.ranked_articles:
            logger.info(
                "event=search_company_fallback_applied query=%s company=%s fallback_results=%s",
                query_text,
                normalized_company,
                len(fallback_retrieval.ranked_articles),
            )
            for ranked_item in fallback_retrieval.ranked_articles:
                ranked_item.matched_fields = sorted(
                    set(ranked_item.matched_fields + ["company_fallback"])
                )
                ranked_item.ranking_explanation = (
                    f"{ranked_item.ranking_explanation}; company_fallback=1"
                )
            retrieval_result = fallback_retrieval

    result_cluster_ids = sorted(
        {
            item.cluster_context.cluster.id
            for item in retrieval_result.ranked_articles
            if item.cluster_context and item.cluster_context.cluster.id
        }
        | {
            cluster_match.cluster_context.cluster.id
            for cluster_match in retrieval_result.ranked_clusters
            if cluster_match.cluster_context and cluster_match.cluster_context.cluster.id
        }
    )
    cluster_intelligence_map = compute_cluster_intelligence_map(
        session=session,
        cluster_ids=result_cluster_ids,
        language=language,
        snapshot_reason="search",
    )
    company_ids_for_risk = sorted(
        {item.article.company_id for item in retrieval_result.ranked_articles if item.article.company_id}
    )
    company_risk_map = compute_company_risks(
        session=session,
        company_ids=company_ids_for_risk,
        language=language,
        persist=True,
    )
    generated_alerts = evaluate_alerts_for_clusters(
        session=session,
        cluster_records=list(cluster_intelligence_map.values()),
        company_risk_map=company_risk_map,
        language=language,
    )

    ranked_articles: list[ArticleOut] = []
    for ranked_match in retrieval_result.ranked_articles:
        article = ranked_match.article
        if article.id is not None:
            _persist_credibility_score(
                session=session,
                article_id=article.id,
                computation=ranked_match.article_credibility,
            )

        cluster_context = ranked_match.cluster_context
        cluster_projection = None
        cluster_intelligence = None
        if cluster_context:
            cluster_projection = ClusterContext(
                cluster=cluster_context.cluster,
                articles=cluster_context.articles,
                credibility=cluster_context.credibility,
                unique_source_count=cluster_context.unique_source_count,
            )
            cluster_id = cluster_context.cluster.id
            if cluster_id:
                cluster_intelligence = cluster_intelligence_map.get(cluster_id)
        ranked_articles.append(
            _serialize_article(
                article=article,
                article_credibility=ranked_match.article_credibility,
                cluster_context=cluster_projection,
                cluster_intelligence=cluster_intelligence,
                ranking_score=ranked_match.ranking_score,
                ranking_explanation=ranked_match.ranking_explanation,
                matched_fields=ranked_match.matched_fields,
            )
        )

    cluster_results = [
        _serialize_cluster_result_with_intelligence(
            cluster_match=cluster_match,
            cluster_intelligence=(
                cluster_intelligence_map.get(cluster_match.cluster_context.cluster.id or 0)
                if cluster_match.cluster_context and cluster_match.cluster_context.cluster.id
                else None
            ),
        )
        for cluster_match in retrieval_result.ranked_clusters
    ]
    market_snapshot = _build_market_snapshot(
        session=session,
        query_text=query_text,
        ranked_articles=retrieval_result.ranked_articles,
        language=language,
    )
    company_universe_preview = _build_company_universe_preview(
        session=session,
        language=language,
    )
    logger.info(
        "event=market_snapshot_built query=%s score=%.2f confidence=%s articles=%s companies=%s sources=%s company_universe=%s",
        query_text,
        market_snapshot.credibility_score,
        market_snapshot.confidence_label,
        market_snapshot.total_articles,
        market_snapshot.unique_companies,
        market_snapshot.independent_sources,
        company_universe_preview.total_companies,
    )

    logger.info(
        "event=hybrid_ranking_completed query=%s article_results=%s cluster_results=%s keyword_matches=%s semantic_matches=%s",
        query_text,
        len(ranked_articles),
        len(cluster_results),
        retrieval_result.keyword_match_count,
        retrieval_result.semantic_match_count,
    )

    query_record = Query(
        query_text=query_text.strip(),
        normalized_query=normalized_query,
        company_filter=normalized_company,
        results_count=len(ranked_articles),
    )
    session.add(query_record)
    session.commit()
    session.refresh(query_record)

    return SearchResponse(
        query_id=query_record.id,
        query=query_record.query_text,
        normalized_query=query_record.normalized_query,
        company_filter=query_record.company_filter,
        total_results=len(ranked_articles),
        results=ranked_articles,
        market_snapshot=market_snapshot,
        company_universe_preview=company_universe_preview,
        cluster_results=cluster_results,
        query_understanding=QueryUnderstandingOut(
            company=parsed_query.company,
            topic=parsed_query.topic,
            keywords=parsed_query.research_keywords,
            date_intent=(parsed_query.date_intent.label if parsed_query.date_intent else None),
            sentiment_intent=parsed_query.sentiment_intent,
            request_types=parsed_query.request_types,
            listed_only=parsed_query.listed_only,
            global_scope=parsed_query.global_scope,
            strict_official_sources=parsed_query.strict_official_sources,
        ),
        retrieval_diagnostics=RetrievalDiagnosticsOut(
            keyword_match_count=retrieval_result.keyword_match_count,
            semantic_match_count=retrieval_result.semantic_match_count,
        ),
        company_risk=[
            _serialize_company_risk(computation)
            for _, computation in sorted(
                company_risk_map.items(),
                key=lambda item: item[1].overall_score,
                reverse=True,
            )
        ],
        generated_alerts=[
            _serialize_alert(alert)
            for alert in generated_alerts
        ],
        created_at=query_record.created_at,
    )
