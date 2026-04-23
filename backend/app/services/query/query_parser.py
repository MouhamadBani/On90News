import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Iterable

from app.core.config import settings
from app.core.text import normalize_text, tokenize_keywords
from app.models import Company
from app.services.query.query_models import DateIntent, ParsedQuery

logger = logging.getLogger(__name__)

LATEST_TERMS = {"latest", "recent", "new", "today", "current"}
OFFICIAL_TERMS = {"official", "filing", "sec", "statement", "disclosure", "regulatory"}
CREDIBLE_TERMS = {"credible", "verified", "confirmed", "reliable", "trusted"}
LISTED_TERMS = {"listed", "public", "publicly", "exchange", "ticker", "stock", "equity"}
GLOBAL_TERMS = {"global", "world", "worldwide", "international", "cross-border"}
NEGATIVE_TERMS = {
    "bad",
    "weak",
    "decline",
    "loss",
    "drop",
    "risk",
    "concern",
    "lawsuit",
    "fraud",
    "delay",
    "negative",
    "downgrade",
}
POSITIVE_TERMS = {
    "good",
    "strong",
    "growth",
    "upside",
    "beat",
    "positive",
    "improve",
    "upgrade",
    "bullish",
}
RISK_TERMS = {"risk", "concern", "exposure", "volatility", "threat", "regulatory", "downside"}
PRIVATE_SCOPE_TERMS = {"private", "startup", "unlisted", "venture"}
STRICT_OFFICIAL_PATTERNS = (
    "official only",
    "only official",
    "official sources only",
    "regulatory filings only",
    "sec filings only",
)
STOPWORDS = {
    "about",
    "with",
    "from",
    "into",
    "that",
    "this",
    "last",
    "only",
    "month",
    "week",
    "year",
    "those",
    "what",
    "on",
    "latest",
    "recent",
    "news",
    "report",
    "reports",
    "official",
    "credible",
    "bad",
    "good",
    "positive",
    "negative",
    "listed",
    "public",
    "global",
    "worldwide",
    "international",
}


def parse_query(raw_query: str, companies: Iterable[Company]) -> ParsedQuery:
    normalized = normalize_text(raw_query)
    tokens = tokenize_keywords(raw_query)
    token_set = set(tokens)

    exact_phrases = _extract_exact_phrases(raw_query)
    listed_only = _detect_listed_only(tokens=token_set)
    global_scope = _detect_global_scope(tokens=token_set, normalized=normalized)
    strict_official_sources = _detect_strict_official_intent(normalized=normalized)

    company_name = _detect_company(normalized=normalized, tokens=token_set, companies=companies)
    date_intent = _detect_date_intent(normalized=normalized, tokens=token_set)
    request_types = _detect_request_types(
        tokens=token_set,
        normalized=normalized,
        listed_only=listed_only,
        global_scope=global_scope,
        strict_official_sources=strict_official_sources,
    )
    sentiment_intent = _detect_sentiment(tokens=token_set)
    topic_terms = _extract_topic_terms(
        tokens=tokens,
        company_name=company_name,
        request_types=request_types,
    )
    research_keywords = _extract_research_keywords(
        tokens=tokens,
        exact_phrases=exact_phrases,
        company_name=company_name,
        request_types=request_types,
    )
    topic = " ".join(research_keywords[:8]) if research_keywords else None

    parsed = ParsedQuery(
        raw_query=raw_query.strip(),
        normalized_query=normalized,
        company=company_name,
        topic=topic,
        topic_terms=topic_terms,
        research_keywords=research_keywords,
        exact_phrases=exact_phrases,
        date_intent=date_intent,
        sentiment_intent=sentiment_intent,
        request_types=request_types,
        tokens=tokens,
        prefer_official="official" in request_types,
        prefer_credible="credible" in request_types,
        listed_only=listed_only,
        global_scope=global_scope,
        strict_official_sources=strict_official_sources,
    )

    logger.info(
        "event=query_parsed raw_query=%s company=%s topic=%s date_intent=%s sentiment=%s request_types=%s listed_only=%s global_scope=%s strict_official=%s keywords=%s exact_phrases=%s",
        parsed.raw_query,
        parsed.company,
        parsed.topic,
        parsed.date_intent.label if parsed.date_intent else None,
        parsed.sentiment_intent,
        parsed.request_types,
        parsed.listed_only,
        parsed.global_scope,
        parsed.strict_official_sources,
        parsed.research_keywords,
        parsed.exact_phrases,
    )
    return parsed


def _detect_company(normalized: str, tokens: set[str], companies: Iterable[Company]) -> str | None:
    matches: list[tuple[int, str]] = []
    for company in companies:
        company_normalized = company.normalized_name
        ticker = normalize_text(company.ticker) if company.ticker else None

        if company_normalized and company_normalized in normalized:
            matches.append((len(company_normalized), company.name))
            continue
        if ticker and ticker in tokens:
            matches.append((len(company.name), company.name))

    if not matches:
        return None
    matches.sort(key=lambda item: item[0], reverse=True)
    return matches[0][1]


def _detect_date_intent(normalized: str, tokens: set[str]) -> DateIntent | None:
    now = datetime.now(timezone.utc)
    start_of_today = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)

    if "today" in tokens:
        return DateIntent(label="today", start_at=start_of_today, end_at=now)
    if "yesterday" in tokens:
        start = start_of_today - timedelta(days=1)
        end = start_of_today
        return DateIntent(label="yesterday", start_at=start, end_at=end)
    if "this week" in normalized:
        start = start_of_today - timedelta(days=start_of_today.weekday())
        return DateIntent(label="this_week", start_at=start, end_at=now)
    if "last week" in normalized:
        end = start_of_today - timedelta(days=start_of_today.weekday())
        start = end - timedelta(days=7)
        return DateIntent(label="last_week", start_at=start, end_at=end)
    if "this month" in normalized:
        start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        return DateIntent(label="this_month", start_at=start, end_at=now)
    if "last month" in normalized:
        month = now.month - 1 if now.month > 1 else 12
        year = now.year if now.month > 1 else now.year - 1
        start = datetime(year, month, 1, tzinfo=timezone.utc)
        end = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
        return DateIntent(label="last_month", start_at=start, end_at=end)
    if "this quarter" in normalized:
        quarter_start_month = ((now.month - 1) // 3) * 3 + 1
        start = datetime(now.year, quarter_start_month, 1, tzinfo=timezone.utc)
        return DateIntent(label="this_quarter", start_at=start, end_at=now)
    if "this year" in normalized:
        start = datetime(now.year, 1, 1, tzinfo=timezone.utc)
        return DateIntent(label="this_year", start_at=start, end_at=now)
    if LATEST_TERMS.intersection(tokens):
        return DateIntent(label="recent_30d", start_at=now - timedelta(days=30), end_at=now)
    return None


def _detect_request_types(
    tokens: set[str],
    normalized: str,
    listed_only: bool,
    global_scope: bool,
    strict_official_sources: bool,
) -> list[str]:
    request_types: list[str] = []
    if LATEST_TERMS.intersection(tokens):
        request_types.append("latest")
    if OFFICIAL_TERMS.intersection(tokens):
        request_types.append("official")
    if CREDIBLE_TERMS.intersection(tokens):
        request_types.append("credible")
    if NEGATIVE_TERMS.intersection(tokens):
        request_types.append("negative")
    if POSITIVE_TERMS.intersection(tokens):
        request_types.append("positive")
    if RISK_TERMS.intersection(tokens):
        request_types.append("risk")
    if "export control" in normalized or "export controls" in normalized:
        request_types.append("regulatory")
    if listed_only:
        request_types.append("listed")
    if global_scope:
        request_types.append("global")
    if strict_official_sources:
        request_types.append("official_only")

    deduped = sorted(set(request_types))
    return deduped


def _detect_sentiment(tokens: set[str]) -> str:
    negative_hits = len(tokens.intersection(NEGATIVE_TERMS)) + len(tokens.intersection(RISK_TERMS))
    positive_hits = len(tokens.intersection(POSITIVE_TERMS))

    if negative_hits > positive_hits and negative_hits > 0:
        return "negative_risk"
    if positive_hits > negative_hits and positive_hits > 0:
        return "positive"
    return "neutral"


def _extract_topic_terms(
    tokens: list[str],
    company_name: str | None,
    request_types: list[str],
) -> list[str]:
    excluded = set(STOPWORDS)
    excluded.update(request_types)
    if company_name:
        excluded.update(tokenize_keywords(company_name))

    topic_terms = [token for token in tokens if token not in excluded]
    # Keep deterministic order but remove duplicates.
    seen: set[str] = set()
    deduped: list[str] = []
    for term in topic_terms:
        if term in seen:
            continue
        seen.add(term)
        deduped.append(term)
    return deduped


def _extract_exact_phrases(raw_query: str) -> list[str]:
    matches = re.findall(r'"([^"]{2,80})"', raw_query)
    cleaned: list[str] = []
    for match in matches:
        phrase = normalize_text(match)
        if not phrase:
            continue
        if phrase not in cleaned:
            cleaned.append(phrase)
    return cleaned


def _extract_research_keywords(
    tokens: list[str],
    exact_phrases: list[str],
    company_name: str | None,
    request_types: list[str],
) -> list[str]:
    excluded = set(STOPWORDS)
    excluded.update(request_types)
    if company_name:
        excluded.update(tokenize_keywords(company_name))

    deduped: list[str] = []
    seen: set[str] = set()

    for phrase in exact_phrases:
        for token in tokenize_keywords(phrase):
            if token in excluded or token in seen:
                continue
            seen.add(token)
            deduped.append(token)

    for token in tokens:
        if token in excluded or token in seen:
            continue
        seen.add(token)
        deduped.append(token)

    return deduped[:16]


def _detect_listed_only(tokens: set[str]) -> bool:
    if PRIVATE_SCOPE_TERMS.intersection(tokens):
        return False
    if LISTED_TERMS.intersection(tokens):
        return True
    return settings.search_listed_companies_default


def _detect_global_scope(tokens: set[str], normalized: str) -> bool:
    if GLOBAL_TERMS.intersection(tokens):
        return True
    if "across markets" in normalized:
        return True
    return settings.search_global_scope_default


def _detect_strict_official_intent(normalized: str) -> bool:
    for pattern in STRICT_OFFICIAL_PATTERNS:
        if pattern in normalized:
            return True
    return False
