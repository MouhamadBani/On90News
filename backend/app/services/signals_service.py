import logging
from datetime import datetime, timedelta, timezone
from threading import Lock

from sqlalchemy import func
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.config import settings
from app.core.decay import exponential_decay
from app.core.language import LanguageCode, is_french
from app.core.scoring import (
    CredibilityComputation,
    compute_credibility,
    recency_weight,
)
from app.core.schemas import (
    CompanyOut,
    CredibilityOut,
    LiveSignalItemOut,
    LiveSignalsResponse,
    SourceOut,
)
from app.core.text import normalize_text
from app.models import Article, Company
from app.services.ingestion_service import ingest_articles_for_query

logger = logging.getLogger(__name__)

_REFRESH_LOCK = Lock()
_LAST_SIGNALS_REFRESH_AT: datetime | None = None


def get_live_signals(
    session: Session,
    limit: int = 24,
    refresh: bool = True,
    force_refresh: bool = False,
    language: LanguageCode = "en",
) -> LiveSignalsResponse:
    global _LAST_SIGNALS_REFRESH_AT

    refresh_triggered = False
    now = datetime.now(timezone.utc)
    if refresh and settings.signals_auto_ingest_enabled:
        with _REFRESH_LOCK:
            if _should_refresh(now=now, force_refresh=force_refresh):
                _refresh_signals_data(session=session, language=language)
                _LAST_SIGNALS_REFRESH_AT = datetime.now(timezone.utc)
                refresh_triggered = True

    lookback_hours = max(settings.signals_lookback_hours, 1)
    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    candidates = _fetch_signal_candidates(
        session=session,
        cutoff=cutoff,
        candidate_limit=max(settings.signals_candidate_pool_size, limit * 4),
    )
    signal_items = _build_signal_items(
        session=session,
        candidates=candidates,
        limit=limit,
        language=language,
    )

    return LiveSignalsResponse(
        generated_at=datetime.now(timezone.utc),
        last_refresh_at=_LAST_SIGNALS_REFRESH_AT,
        refresh_triggered=refresh_triggered,
        window_hours=lookback_hours,
        total_results=len(signal_items),
        results=signal_items,
    )


def _should_refresh(now: datetime, force_refresh: bool) -> bool:
    if force_refresh:
        return True
    if _LAST_SIGNALS_REFRESH_AT is None:
        return True
    elapsed = (now - _LAST_SIGNALS_REFRESH_AT).total_seconds()
    return elapsed >= max(settings.signals_refresh_interval_seconds, 30)


def _refresh_signals_data(session: Session, language: LanguageCode) -> None:
    companies = _resolve_signal_companies(session=session)
    worldwide_queries = _build_worldwide_refresh_queries()
    refresh_queries = _dedupe_preserve_order(companies + worldwide_queries)
    refresh_queries = refresh_queries[: max(settings.signals_max_refresh_queries, 1)]
    if not refresh_queries:
        logger.warning("event=signals_refresh_skipped reason=no_queries")
        return

    focus_terms = settings.signals_focus_terms[:10]
    focus_clause = " ".join(term for term in focus_terms if term)
    total_fetched = 0
    total_stored = 0
    total_duplicates = 0
    queries_executed = 0

    company_query_count = 0
    worldwide_query_count = 0
    company_name_keys = {normalize_text(name) for name in companies}

    for query_seed in refresh_queries:
        query_text = f"{query_seed} {focus_clause}".strip()
        if not query_text:
            continue
        if normalize_text(query_seed) in company_name_keys:
            company_query_count += 1
        else:
            worldwide_query_count += 1
        ingestion_result = ingest_articles_for_query(session=session, query=query_text)
        queries_executed += 1
        total_fetched += ingestion_result.fetched_count
        total_stored += ingestion_result.stored_count
        total_duplicates += ingestion_result.duplicates_skipped

    logger.info(
        "event=signals_refresh_completed company_queries=%s worldwide_queries=%s companies_target=%s total_queries=%s fetched=%s stored=%s duplicates_skipped=%s lang=%s",
        company_query_count,
        worldwide_query_count,
        len(companies),
        queries_executed,
        total_fetched,
        total_stored,
        total_duplicates,
        language,
    )


def _resolve_signal_companies(session: Session) -> list[str]:
    configured = [item.strip() for item in settings.signals_companies if item.strip()]
    if configured:
        return _dedupe_preserve_order(configured[: max(settings.signals_max_companies, 1)])

    sample_size = max(settings.signals_max_companies, 1)
    hot_companies = session.exec(
        select(Company.name)
        .outerjoin(Article, Article.company_id == Company.id)
        .group_by(Company.id, Company.name)
        .order_by(
            func.max(Article.published_at).desc(),
            func.count(Article.id).desc(),
            Company.name.asc(),
        )
        .limit(sample_size)
    ).all()
    resolved = _dedupe_preserve_order([name for name in hot_companies if name])
    if len(resolved) >= sample_size:
        return resolved[:sample_size]

    remaining = sample_size - len(resolved)
    additional = session.exec(
        select(Company.name)
        .where(Company.name.is_not(None), Company.name != "")
        .order_by(Company.name.asc())
        .limit(remaining * 3)
    ).all()
    return _dedupe_preserve_order(resolved + [name for name in additional if name])[
        :sample_size
    ]


def _build_worldwide_refresh_queries() -> list[str]:
    configured = [item.strip() for item in settings.signals_worldwide_queries if item.strip()]
    if not configured:
        return []
    return _dedupe_preserve_order(configured)


def _fetch_signal_candidates(
    session: Session,
    cutoff: datetime,
    candidate_limit: int,
) -> list[Article]:
    statement = (
        select(Article)
        .options(
            selectinload(Article.source),
            selectinload(Article.company),
            selectinload(Article.cluster),
        )
        .join(Company, Company.id == Article.company_id)
        .where(Article.published_at >= cutoff)
        .order_by(Article.published_at.desc())
        .limit(candidate_limit)
    )
    return list(session.exec(statement).all())


def _build_signal_items(
    session: Session,
    candidates: list[Article],
    limit: int,
    language: LanguageCode,
) -> list[LiveSignalItemOut]:
    cluster_ids = sorted({article.cluster_id for article in candidates if article.cluster_id})
    cluster_context_map = _build_cluster_context_map(
        session=session,
        cluster_ids=cluster_ids,
        language=language,
    )

    visited_clusters: set[int] = set()
    visited_titles: set[str] = set()
    max_items_per_company = max(settings.signals_max_items_per_company, 1)
    scored_items: list[tuple[float, LiveSignalItemOut]] = []

    for article in candidates:
        if article.cluster_id and article.cluster_id in visited_clusters:
            continue
        title_key = article.normalized_title or normalize_text(article.title)
        if not article.cluster_id and title_key in visited_titles:
            continue
        if article.cluster_id:
            visited_clusters.add(article.cluster_id)
        else:
            visited_titles.add(title_key)

        article_credibility = compute_credibility(
            [article],
            context_label="article report",
            language=language,
        )
        cluster_context = (
            cluster_context_map.get(article.cluster_id) if article.cluster_id else None
        )
        active_credibility = (
            cluster_context["credibility"] if cluster_context else article_credibility
        )
        independent_sources = (
            cluster_context["unique_source_count"]
            if cluster_context
            else article_credibility.independent_source_count
        )

        impact_score = _compute_impact_score(
            article=article,
            credibility=active_credibility,
            independent_sources=independent_sources,
        )
        item = LiveSignalItemOut(
            id=article.id,
            title=article.title,
            summary=article.summary,
            url=article.url,
            published_at=article.published_at,
            source=SourceOut(
                id=article.source.id,
                name=article.source.name,
                tier=article.source.tier,
                is_official=article.source.is_official,
                domain=article.source.domain,
            ),
            company=CompanyOut(
                id=article.company.id,
                name=article.company.name,
                ticker=article.company.ticker,
            ),
            cluster_topic=article.cluster.topic if article.cluster else None,
            impact_score=impact_score,
            impact_label=_impact_label(impact_score),
            independent_sources=independent_sources,
            credibility=_serialize_credibility(active_credibility),
            reason=_build_signal_reason(
                article=article,
                independent_sources=independent_sources,
                impact_score=impact_score,
                language=language,
            ),
        )
        scored_items.append((impact_score, item))

    scored_items.sort(
        key=lambda pair: (pair[0], pair[1].published_at),
        reverse=True,
    )
    selected_items: list[LiveSignalItemOut] = []
    company_item_counts: dict[str, int] = {}
    for _, item in scored_items:
        company_key = normalize_text(item.company.name)
        company_count = company_item_counts.get(company_key, 0)
        if company_count >= max_items_per_company:
            continue
        selected_items.append(item)
        company_item_counts[company_key] = company_count + 1
        if len(selected_items) >= limit:
            break

    logger.info(
        "event=signals_feed_built candidates=%s selected=%s unique_companies=%s max_items_per_company=%s",
        len(candidates),
        len(selected_items),
        len({normalize_text(item.company.name) for item in selected_items}),
        max_items_per_company,
    )
    return selected_items


def _build_cluster_context_map(
    session: Session,
    cluster_ids: list[int],
    language: LanguageCode,
) -> dict[int, dict[str, object]]:
    if not cluster_ids:
        return {}

    cluster_articles = session.exec(
        select(Article)
        .options(selectinload(Article.source))
        .where(Article.cluster_id.in_(cluster_ids))
    ).all()
    grouped: dict[int, list[Article]] = {cluster_id: [] for cluster_id in cluster_ids}
    for article in cluster_articles:
        if article.cluster_id is not None:
            grouped[article.cluster_id].append(article)

    context: dict[int, dict[str, object]] = {}
    for cluster_id, articles in grouped.items():
        if not articles:
            continue
        credibility = compute_credibility(
            articles,
            context_label="event cluster",
            language=language,
        )
        unique_source_count = len({article.source_id for article in articles if article.source_id})
        context[cluster_id] = {
            "credibility": credibility,
            "unique_source_count": unique_source_count,
        }
    return context


def _compute_impact_score(
    article: Article,
    credibility: CredibilityComputation,
    independent_sources: int,
) -> float:
    tier_signal = 1.0 if article.source.tier == 1 else 0.7 if article.source.tier == 2 else 0.4
    credibility_signal = min(max(credibility.score / 6.0, 0.0), 1.0)
    recency_signal = min(max(recency_weight(article.published_at), 0.0), 1.0)
    source_independence_signal = min(max(independent_sources / 5.0, 0.0), 1.0)
    official_signal = 1.0 if article.source.is_official else 0.0

    score = (
        0.38 * credibility_signal
        + 0.24 * source_independence_signal
        + 0.22 * recency_signal
        + 0.10 * tier_signal
        + 0.06 * official_signal
    ) * 100.0
    if settings.decay_enabled:
        decay_multiplier = exponential_decay(
            since=article.published_at,
            half_life_hours=max(settings.decay_half_life_hours, 1.0),
        )
        # Keep a floor so still-relevant but older events are not fully suppressed.
        score *= 0.55 + 0.45 * decay_multiplier
    return round(score, 2)


def _impact_label(score: float) -> str:
    if score >= 78:
        return "Very High"
    if score >= 60:
        return "High"
    if score >= 42:
        return "Moderate"
    return "Low"


def _build_signal_reason(
    article: Article,
    independent_sources: int,
    impact_score: float,
    language: LanguageCode,
) -> str:
    recency = recency_weight(article.published_at)
    if recency >= 1.0:
        recency_label = "published in last 24h"
    elif recency >= 0.9:
        recency_label = "published this week"
    elif recency >= 0.75:
        recency_label = "published this month"
    else:
        recency_label = "older but still active"

    if is_french(language):
        parts = [
            f"Impact {impact_score:.1f}",
            recency_label.replace("published ", "publie "),
            f"source niveau {article.source.tier}",
            f"{independent_sources} source(s) independante(s)",
        ]
        if article.source.is_official:
            parts.append("confirmation officielle")
        return ", ".join(parts)

    parts = [
        f"Impact {impact_score:.1f}",
        recency_label,
        f"tier {article.source.tier} source",
        f"{independent_sources} independent sources",
    ]
    if article.source.is_official:
        parts.append("official confirmation")
    return ", ".join(parts)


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


def _dedupe_preserve_order(values: list[str]) -> list[str]:
    output: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalized = normalize_text(value)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        output.append(value.strip())
    return output
