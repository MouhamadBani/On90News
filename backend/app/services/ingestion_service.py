import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

from sqlmodel import Session, select

from app.core.config import settings
from app.core.source_registry import resolve_source_defaults
from app.core.text import normalize_text
from app.models import Article, Company, Source
from app.models.base import utc_now
from app.providers import (
    BaseProvider,
    MockProvider,
    NormalizedProviderArticle,
    ProviderConfigurationError,
    ProviderFetchError,
    ProviderRateLimitError,
    build_provider_instances,
)
from app.services.clustering.cluster_service import assign_article_to_cluster

logger = logging.getLogger(__name__)

_INFERRED_COMPANY_PATTERN = re.compile(
    r"\b[A-Z][A-Za-z0-9&'.-]{1,}(?:\s+[A-Z][A-Za-z0-9&'.-]{1,}){0,3}\b"
)
_SOURCE_PREFIX_BLOCKLIST = {
    "reuters",
    "bloomberg",
    "financial times",
    "ft",
    "wsj",
    "wall street journal",
    "cnbc",
    "forbes",
    "associated press",
    "ap",
    "sec",
}
_INFERRED_COMPANY_BLOCKLIST = {
    "global",
    "world",
    "market",
    "markets",
    "business",
    "businesses",
    "economy",
    "economic",
    "company",
    "companies",
    "investors",
    "analysts",
    "stocks",
    "shares",
    "government",
    "industry",
    "industries",
    "trade",
    "supply chain",
    "startups",
    "startup",
    "small business",
    "large business",
    "europe",
    "asia",
    "america",
    "africa",
    "middle east",
    "federal reserve",
}
_INFERRED_COMPANY_TOKEN_BLOCKLIST = {
    "global",
    "world",
    "market",
    "markets",
    "business",
    "businesses",
    "economy",
    "economic",
    "company",
    "companies",
    "investors",
    "analysts",
    "stocks",
    "shares",
    "government",
    "industry",
    "industries",
    "trade",
    "small",
    "large",
    "major",
    "latest",
    "breaking",
    "update",
}


@dataclass
class ProviderIngestionStats:
    provider_name: str
    fetched_count: int = 0
    normalized_count: int = 0
    stored_count: int = 0
    duplicates_skipped: int = 0
    invalid_skipped: int = 0
    fetch_errors: int = 0
    fallback_used: bool = False


@dataclass
class IngestionResult:
    query: str
    started_at: datetime
    finished_at: datetime
    provider_stats: list[ProviderIngestionStats]
    fetched_count: int
    normalized_count: int
    stored_count: int
    duplicates_skipped: int


def ingest_articles_for_query(
    session: Session,
    query: str,
    providers: list[BaseProvider] | None = None,
) -> IngestionResult:
    started_at = datetime.now(timezone.utc)
    provider_instances = providers or build_provider_instances()
    provider_names = [provider.provider_name for provider in provider_instances]
    configured_provider_names = set(provider_names)

    logger.info("event=ingestion_started query=%s providers=%s", query, provider_names)

    source_cache: dict[str, Source] = {}
    company_cache: dict[str, Company] = {}
    provider_stats: list[ProviderIngestionStats] = []
    in_batch_signatures: set[tuple[str, str, datetime]] = set()

    total_fetched = 0
    total_normalized = 0
    total_stored = 0
    total_duplicates = 0

    for provider in provider_instances:
        stats = ProviderIngestionStats(provider_name=provider.provider_name)
        provider_stats.append(stats)

        fetched_payloads, payload_provider = _fetch_from_provider_with_fallback(
            provider=provider,
            query=query,
            configured_provider_names=configured_provider_names,
            stats=stats,
        )
        fetched_payloads = fetched_payloads[: settings.ingestion_max_articles_per_provider]
        stats.fetched_count = len(fetched_payloads)
        total_fetched += stats.fetched_count

        logger.info(
            "event=provider_fetch_completed provider=%s query=%s fetched=%s",
            provider.provider_name,
            query,
            stats.fetched_count,
        )

        for payload in fetched_payloads:
            try:
                normalized = payload_provider.normalize(payload)
            except Exception:
                stats.invalid_skipped += 1
                logger.exception(
                    "event=provider_normalization_failed provider=%s normalization_provider=%s query=%s",
                    provider.provider_name,
                    payload_provider.provider_name,
                    query,
                )
                continue

            if not _is_valid(normalized):
                stats.invalid_skipped += 1
                continue

            stats.normalized_count += 1
            total_normalized += 1

            source = _get_or_create_source(
                session=session,
                source_name=normalized.source,
                source_cache=source_cache,
            )
            company = _get_or_create_company(
                session=session,
                normalized_article=normalized,
                company_cache=company_cache,
            )

            if not company:
                stats.invalid_skipped += 1
                continue

            signature = (
                source.normalized_name,
                normalize_text(normalized.title),
                normalized.published_at_utc,
            )
            if signature in in_batch_signatures:
                stats.duplicates_skipped += 1
                total_duplicates += 1
                continue
            in_batch_signatures.add(signature)

            if _is_duplicate_in_database(session, source.id, normalized):
                stats.duplicates_skipped += 1
                total_duplicates += 1
                continue

            if _is_near_duplicate(session, source.id, normalized):
                stats.duplicates_skipped += 1
                total_duplicates += 1
                continue

            article = Article(
                title=normalized.title.strip(),
                normalized_title=normalize_text(normalized.title),
                normalized_text=normalized.normalized_text,
                summary=(normalized.summary or normalized.content or "").strip() or None,
                url=normalized.url.strip(),
                source_id=source.id,
                company_id=company.id,
                cluster_id=None,
                published_at=normalized.published_at_utc,
                ingested_at=utc_now(),
            )
            session.add(article)
            session.flush()

            cluster_result = assign_article_to_cluster(session=session, article=article)
            logger.info(
                "event=ingested_article_clustered article_id=%s cluster_id=%s assigned_existing=%s unique_sources=%s cluster_article_count=%s",
                cluster_result.article_id,
                cluster_result.cluster_id,
                cluster_result.assigned_existing,
                cluster_result.unique_source_count,
                cluster_result.article_count,
            )
            stats.stored_count += 1
            total_stored += 1

        session.commit()

    finished_at = datetime.now(timezone.utc)
    logger.info(
        "event=ingestion_finished query=%s fetched=%s normalized=%s stored=%s duplicates_skipped=%s providers=%s",
        query,
        total_fetched,
        total_normalized,
        total_stored,
        total_duplicates,
        provider_names,
    )

    return IngestionResult(
        query=query,
        started_at=started_at,
        finished_at=finished_at,
        provider_stats=provider_stats,
        fetched_count=total_fetched,
        normalized_count=total_normalized,
        stored_count=total_stored,
        duplicates_skipped=total_duplicates,
    )


def _fetch_from_provider_with_fallback(
    provider: BaseProvider,
    query: str,
    configured_provider_names: set[str],
    stats: ProviderIngestionStats,
) -> tuple[list[dict], BaseProvider]:
    try:
        return provider.fetch_articles(query), provider
    except ProviderRateLimitError as error:
        stats.fetch_errors += 1
        logger.warning(
            "event=provider_rate_limited provider=%s query=%s error=%s",
            provider.provider_name,
            query,
            str(error),
        )
    except ProviderConfigurationError as error:
        stats.fetch_errors += 1
        logger.error(
            "event=provider_configuration_error provider=%s query=%s error=%s",
            provider.provider_name,
            query,
            str(error),
        )
    except ProviderFetchError as error:
        stats.fetch_errors += 1
        logger.error(
            "event=provider_fetch_error provider=%s query=%s error=%s",
            provider.provider_name,
            query,
            str(error),
        )
    except Exception:
        stats.fetch_errors += 1
        logger.exception(
            "event=provider_fetch_unexpected_error provider=%s query=%s",
            provider.provider_name,
            query,
        )

    should_fallback = (
        settings.ingestion_fallback_to_mock
        and provider.provider_name != "mock"
        and "mock" not in configured_provider_names
    )
    if not should_fallback:
        return [], provider

    mock_provider = MockProvider()
    stats.fallback_used = True
    logger.warning(
        "event=provider_fallback_to_mock provider=%s query=%s fallback_provider=%s",
        provider.provider_name,
        query,
        mock_provider.provider_name,
    )
    try:
        return mock_provider.fetch_articles(query), mock_provider
    except Exception:
        logger.exception(
            "event=provider_fallback_failed provider=%s query=%s",
            provider.provider_name,
            query,
        )
        return [], provider


def _is_valid(article: NormalizedProviderArticle) -> bool:
    return all(
        [
            bool(article.title and article.title.strip()),
            bool(article.source and article.source.strip()),
            bool(article.url and article.url.strip()),
            bool(article.published_at),
        ]
    )


def _get_or_create_source(
    session: Session,
    source_name: str,
    source_cache: dict[str, Source],
) -> Source:
    normalized_name = normalize_text(source_name)
    if normalized_name in source_cache:
        return source_cache[normalized_name]

    source = session.exec(
        select(Source).where(Source.normalized_name == normalized_name)
    ).first()
    if source:
        source_cache[normalized_name] = source
        return source

    defaults = resolve_source_defaults(source_name)
    source = Source(
        name=defaults.name if defaults else source_name.strip(),
        normalized_name=normalized_name,
        domain=defaults.domain if defaults else None,
        tier=defaults.tier if defaults else 3,
        is_official=defaults.is_official if defaults else False,
    )
    session.add(source)
    session.flush()
    source_cache[normalized_name] = source
    return source


def _get_or_create_company(
    session: Session,
    normalized_article: NormalizedProviderArticle,
    company_cache: dict[str, Company],
) -> Company | None:
    detected_company = _detect_company_name(
        session=session,
        normalized_article=normalized_article,
    )
    inferred_company = None
    if not normalized_article.company and not detected_company:
        inferred_company = _infer_company_name_from_title(normalized_article)
        if inferred_company:
            logger.info(
                "event=company_inferred_from_title inferred_company=%s source=%s title=%s",
                inferred_company,
                normalized_article.source,
                normalized_article.title,
            )

    candidate = normalized_article.company or detected_company or inferred_company
    if not candidate:
        logger.debug(
            "event=company_not_detected source=%s title=%s",
            normalized_article.source,
            normalized_article.title,
        )
        return None

    normalized_name = normalize_text(candidate)
    if normalized_name in company_cache:
        return company_cache[normalized_name]

    company = session.exec(
        select(Company).where(Company.normalized_name == normalized_name)
    ).first()
    if company:
        company_cache[normalized_name] = company
        return company

    company = Company(
        name=candidate.strip(),
        normalized_name=normalized_name,
        ticker=None,
    )
    session.add(company)
    session.flush()
    company_cache[normalized_name] = company
    return company


def _detect_company_name(
    session: Session,
    normalized_article: NormalizedProviderArticle,
) -> str | None:
    haystack = normalized_article.normalized_text
    companies = session.exec(select(Company)).all()
    for company in companies:
        if company.normalized_name in haystack:
            return company.name
        if company.ticker and normalize_text(company.ticker) in haystack:
            return company.name
    return None


def _infer_company_name_from_title(
    normalized_article: NormalizedProviderArticle,
) -> str | None:
    title = (normalized_article.title or "").strip()
    if not title:
        return None

    candidate_title = title
    if ":" in candidate_title:
        prefix, remainder = candidate_title.split(":", 1)
        if normalize_text(prefix) in _SOURCE_PREFIX_BLOCKLIST:
            candidate_title = remainder.strip()

    for match in _INFERRED_COMPANY_PATTERN.finditer(candidate_title):
        candidate = match.group(0).strip(" -|,:;")
        if _is_valid_inferred_company(candidate):
            return candidate
    return None


def _is_valid_inferred_company(candidate: str) -> bool:
    normalized_candidate = normalize_text(candidate)
    if not normalized_candidate or normalized_candidate in _INFERRED_COMPANY_BLOCKLIST:
        return False

    tokens = normalized_candidate.split()
    if not tokens or len(tokens) > 4:
        return False
    if len(normalized_candidate) < 3:
        return False

    if tokens[0] == "the":
        normalized_candidate = " ".join(tokens[1:])
        tokens = normalized_candidate.split()
        if not tokens:
            return False

    if all(token in _INFERRED_COMPANY_TOKEN_BLOCKLIST for token in tokens):
        return False
    if len(tokens) == 1 and tokens[0] in _INFERRED_COMPANY_TOKEN_BLOCKLIST:
        return False

    if normalized_candidate in _SOURCE_PREFIX_BLOCKLIST:
        return False

    return True


def _is_duplicate_in_database(
    session: Session,
    source_id: int,
    normalized_article: NormalizedProviderArticle,
) -> bool:
    normalized_title = normalize_text(normalized_article.title)
    already_exists = session.exec(
        select(Article.id).where(
            Article.source_id == source_id,
            Article.normalized_title == normalized_title,
            Article.published_at == normalized_article.published_at_utc,
        )
    ).first()
    if already_exists:
        return True

    duplicate_url = session.exec(
        select(Article.id).where(Article.url == normalized_article.url)
    ).first()
    return bool(duplicate_url)


def _is_near_duplicate(
    session: Session,
    source_id: int,
    normalized_article: NormalizedProviderArticle,
) -> bool:
    target_text = normalized_article.normalized_text
    if not target_text:
        return False

    window_start = normalized_article.published_at_utc - timedelta(days=2)
    window_end = normalized_article.published_at_utc + timedelta(days=2)
    candidates = session.exec(
        select(Article.normalized_text).where(
            Article.source_id == source_id,
            Article.published_at >= window_start,
            Article.published_at <= window_end,
        )
    ).all()

    for candidate_text in candidates:
        if not candidate_text:
            continue
        ratio = SequenceMatcher(None, target_text, candidate_text).ratio()
        if ratio >= settings.ingestion_similarity_threshold:
            return True
    return False
