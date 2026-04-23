import logging

from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.config import settings
from app.core.text import normalize_text
from app.models import Article, ArticleCluster, Company, Source
from app.services.query.query_models import ParsedQuery
from app.services.retrieval.base_retriever import BaseRetriever, RetrieverMatch

logger = logging.getLogger(__name__)


class KeywordRetriever(BaseRetriever):
    retriever_name = "keyword-retriever-v1"

    def retrieve(
        self,
        session: Session,
        parsed_query: ParsedQuery,
        limit: int,
        company_filter: str | None = None,
    ) -> list[RetrieverMatch]:
        statement = (
            select(Article)
            .options(
                selectinload(Article.company),
                selectinload(Article.source),
                selectinload(Article.cluster),
            )
            .join(Company, Company.id == Article.company_id)
            .join(Source, Source.id == Article.source_id)
            .outerjoin(ArticleCluster, ArticleCluster.id == Article.cluster_id)
            .order_by(Article.published_at.desc())
            .limit(settings.retrieval_candidate_pool_size)
        )
        statement = _apply_structured_filters(
            statement=statement,
            parsed_query=parsed_query,
            company_filter=company_filter,
        )

        articles = session.exec(statement).all()
        tokens = parsed_query.topic_terms if parsed_query.topic_terms else parsed_query.tokens
        if not tokens:
            tokens = parsed_query.normalized_query.split()

        matches: list[RetrieverMatch] = []
        for article in articles:
            if article.id is None:
                continue
            score, matched_fields = _score_article_keyword_match(
                article=article,
                tokens=tokens,
                prefer_official=parsed_query.prefer_official,
                prefer_listed=parsed_query.listed_only,
            )
            if score < settings.retrieval_keyword_min_score:
                continue
            matches.append(
                RetrieverMatch(
                    article_id=article.id,
                    score=score,
                    matched_fields=matched_fields,
                    explanation=(
                        f"keyword_score={score:.3f}; matched_fields={','.join(matched_fields)}"
                    ),
                )
            )

        matches.sort(key=lambda item: item.score, reverse=True)
        capped = matches[: max(limit * 8, limit)]
        logger.info(
            "event=keyword_matches_found query=%s total_candidates=%s matches=%s",
            parsed_query.raw_query,
            len(articles),
            len(capped),
        )
        return capped


def _apply_structured_filters(
    statement,
    parsed_query: ParsedQuery,
    company_filter: str | None,
):
    company_constraint = company_filter.strip() if company_filter else parsed_query.company
    if company_constraint:
        statement = statement.where(Company.name.ilike(f"%{company_constraint}%"))

    if parsed_query.listed_only:
        statement = statement.where(Company.ticker.is_not(None), Company.ticker != "")

    if parsed_query.strict_official_sources:
        statement = statement.where(Source.is_official.is_(True))

    if parsed_query.date_intent and parsed_query.date_intent.start_at:
        statement = statement.where(Article.published_at >= parsed_query.date_intent.start_at)
    if parsed_query.date_intent and parsed_query.date_intent.end_at:
        statement = statement.where(Article.published_at <= parsed_query.date_intent.end_at)

    return statement


def _score_article_keyword_match(
    article: Article,
    tokens: list[str],
    prefer_official: bool,
    prefer_listed: bool,
) -> tuple[float, list[str]]:
    normalized_title = article.normalized_title or normalize_text(article.title)
    normalized_text = article.normalized_text or normalized_title
    company_name = article.company.normalized_name if article.company else ""
    source_name = article.source.normalized_name if article.source else ""
    cluster_topic = normalize_text(article.cluster.topic) if article.cluster else ""

    token_count = max(len(tokens), 1)
    title_hits = _hit_ratio(normalized_title, tokens, token_count)
    text_hits = _hit_ratio(normalized_text, tokens, token_count)
    company_hits = _hit_ratio(company_name, tokens, token_count)
    source_hits = _hit_ratio(source_name, tokens, token_count)
    cluster_hits = _hit_ratio(cluster_topic, tokens, token_count)

    score = (
        0.35 * title_hits
        + 0.25 * text_hits
        + 0.15 * company_hits
        + 0.15 * cluster_hits
        + 0.10 * source_hits
    )
    matched_fields: list[str] = []
    if title_hits > 0:
        matched_fields.append("title")
    if text_hits > 0:
        matched_fields.append("normalized_text")
    if company_hits > 0:
        matched_fields.append("company")
    if source_hits > 0:
        matched_fields.append("source")
    if cluster_hits > 0:
        matched_fields.append("cluster_topic")

    if prefer_official and article.source and article.source.is_official:
        score += 0.10
        matched_fields.append("official_source_boost")
    if prefer_listed and article.company and article.company.ticker:
        score += 0.05
        matched_fields.append("listed_company_boost")

    return (min(round(score, 4), 1.0), sorted(set(matched_fields)))


def _hit_ratio(field_value: str, tokens: list[str], token_count: int) -> float:
    if not field_value:
        return 0.0
    hits = 0
    for token in tokens:
        if token and token in field_value:
            hits += 1
    return min(hits / token_count, 1.0)
