import logging
from collections import Counter
from math import sqrt

from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.config import settings
from app.core.text import tokenize_keywords
from app.models import Article, ArticleCluster, Company, Source
from app.services.query.query_models import ParsedQuery
from app.services.retrieval.base_retriever import BaseRetriever, RetrieverMatch

logger = logging.getLogger(__name__)


class SemanticRetriever(BaseRetriever):
    retriever_name = "semantic-retriever-v1"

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

        query_text = _build_query_semantic_text(parsed_query)
        query_tokens = tokenize_keywords(query_text)
        if not query_tokens:
            return []

        matches: list[RetrieverMatch] = []
        for article in articles:
            if article.id is None:
                continue
            semantic_text = _build_article_semantic_text(article)
            article_tokens = tokenize_keywords(semantic_text)
            score = _cosine_similarity(query_tokens, article_tokens)
            if score < settings.retrieval_semantic_min_score:
                continue
            matched_fields = ["semantic_context"]
            if article.cluster and any(
                token in tokenize_keywords(article.cluster.topic) for token in query_tokens
            ):
                matched_fields.append("semantic_cluster_topic")

            matches.append(
                RetrieverMatch(
                    article_id=article.id,
                    score=round(score, 4),
                    matched_fields=matched_fields,
                    explanation=f"semantic_score={score:.3f}",
                )
            )

        matches.sort(key=lambda item: item.score, reverse=True)
        capped = matches[: max(limit * 8, limit)]
        logger.info(
            "event=semantic_matches_found query=%s total_candidates=%s matches=%s",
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


def _build_query_semantic_text(parsed_query: ParsedQuery) -> str:
    segments = [
        parsed_query.normalized_query,
        parsed_query.topic or "",
        parsed_query.company or "",
        " ".join(parsed_query.research_keywords),
        " ".join(parsed_query.exact_phrases),
        " ".join(parsed_query.request_types),
    ]
    return " ".join(segment for segment in segments if segment).strip()


def _build_article_semantic_text(article: Article) -> str:
    segments = [
        article.title,
        article.normalized_text,
        article.summary or "",
        article.company.name if article.company else "",
        article.source.name if article.source else "",
        article.cluster.topic if article.cluster else "",
    ]
    return " ".join(segment for segment in segments if segment).strip().lower()


def _cosine_similarity(left_tokens: list[str], right_tokens: list[str]) -> float:
    if not left_tokens or not right_tokens:
        return 0.0

    left = Counter(left_tokens)
    right = Counter(right_tokens)
    dot = 0.0
    for token, value in left.items():
        dot += value * right.get(token, 0)
    left_norm = sqrt(sum(value * value for value in left.values()))
    right_norm = sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)
