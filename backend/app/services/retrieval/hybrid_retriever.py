import logging
from dataclasses import dataclass

from app.core.language import LanguageCode, is_french
from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.config import settings
from app.core.scoring import CredibilityComputation, compute_credibility
from app.models import Article, ArticleCluster
from app.services.query.query_models import ParsedQuery
from app.services.retrieval.base_retriever import RetrieverMatch
from app.services.retrieval.keyword_retriever import KeywordRetriever
from app.services.retrieval.ranking import compute_hybrid_rank, normalize_credibility_score
from app.services.retrieval.semantic_retriever import SemanticRetriever
from app.services.scoring.impact_service import compute_impact

logger = logging.getLogger(__name__)


@dataclass
class ClusterRankingContext:
    cluster: ArticleCluster
    articles: list[Article]
    credibility: CredibilityComputation
    unique_source_count: int


@dataclass
class RankedArticleMatch:
    article: Article
    keyword_score: float
    semantic_score: float
    ranking_score: float
    ranking_explanation: str
    matched_fields: list[str]
    article_credibility: CredibilityComputation
    cluster_context: ClusterRankingContext | None
    impact_score: float | None


@dataclass
class RankedClusterMatch:
    cluster_context: ClusterRankingContext
    ranking_score: float
    ranking_explanation: str
    matched_fields: list[str]


@dataclass
class HybridRetrievalResult:
    ranked_articles: list[RankedArticleMatch]
    ranked_clusters: list[RankedClusterMatch]
    keyword_match_count: int
    semantic_match_count: int


class HybridRetriever:
    def __init__(
        self,
        keyword_retriever: KeywordRetriever | None = None,
        semantic_retriever: SemanticRetriever | None = None,
    ) -> None:
        self.keyword_retriever = keyword_retriever or KeywordRetriever()
        self.semantic_retriever = semantic_retriever or SemanticRetriever()

    def retrieve(
        self,
        session: Session,
        parsed_query: ParsedQuery,
        limit: int,
        company_filter: str | None = None,
        language: LanguageCode = "en",
    ) -> HybridRetrievalResult:
        keyword_matches = self.keyword_retriever.retrieve(
            session=session,
            parsed_query=parsed_query,
            limit=limit,
            company_filter=company_filter,
        )
        semantic_matches = self.semantic_retriever.retrieve(
            session=session,
            parsed_query=parsed_query,
            limit=limit,
            company_filter=company_filter,
        )

        keyword_map = {match.article_id: match for match in keyword_matches}
        semantic_map = {match.article_id: match for match in semantic_matches}
        candidate_ids = sorted(set(keyword_map.keys()) | set(semantic_map.keys()))

        if not candidate_ids:
            logger.info(
                "event=hybrid_retrieval_empty query=%s keyword_matches=%s semantic_matches=%s",
                parsed_query.raw_query,
                len(keyword_matches),
                len(semantic_matches),
            )
            return HybridRetrievalResult(
                ranked_articles=[],
                ranked_clusters=[],
                keyword_match_count=0,
                semantic_match_count=0,
            )

        articles = session.exec(
            select(Article)
            .options(
                selectinload(Article.source),
                selectinload(Article.company),
                selectinload(Article.cluster),
            )
            .where(Article.id.in_(candidate_ids))
        ).all()
        articles_by_id = {article.id: article for article in articles}
        cluster_context_map = _build_cluster_context_map(
            session=session,
            articles=articles,
            language=language,
        )
        impact_enabled_for_ranking = (
            settings.ranking_include_impact and settings.ranking_impact_weight > 0
        )
        cluster_impact_map: dict[int, float] = {}
        if impact_enabled_for_ranking:
            for cluster_id, context in cluster_context_map.items():
                cluster_impact_map[cluster_id] = compute_impact(
                    evidence_articles=context.articles,
                    language=language,
                ).score

        ranked_articles: list[RankedArticleMatch] = []
        for article_id in candidate_ids:
            article = articles_by_id.get(article_id)
            if not article:
                continue

            keyword_score = keyword_map.get(article_id).score if article_id in keyword_map else 0.0
            semantic_score = (
                semantic_map.get(article_id).score if article_id in semantic_map else 0.0
            )
            matched_fields = sorted(
                set(keyword_map.get(article_id).matched_fields if article_id in keyword_map else [])
                | set(
                    semantic_map.get(article_id).matched_fields if article_id in semantic_map else []
                )
            )

            article_credibility = compute_credibility(
                [article],
                context_label="article report",
                language=language,
            )
            cluster_context = (
                cluster_context_map.get(article.cluster_id) if article.cluster_id else None
            )
            credibility_for_ranking = (
                cluster_context.credibility.score
                if cluster_context
                else article_credibility.score
            )
            official_support = bool(
                (article.source and article.source.is_official)
                or (
                    cluster_context
                    and cluster_context.credibility.official_bonus > 0
                )
            )
            impact_score = None
            if impact_enabled_for_ranking:
                if cluster_context and cluster_context.cluster.id:
                    impact_score = cluster_impact_map.get(cluster_context.cluster.id)
                if impact_score is None:
                    impact_score = compute_impact(
                        evidence_articles=[article],
                        language=language,
                    ).score
            ranking = compute_hybrid_rank(
                keyword_score=keyword_score,
                semantic_score=semantic_score,
                credibility_score=credibility_for_ranking,
                published_at=article.published_at,
                official_support=official_support,
                impact_score=impact_score,
                prefer_latest="latest" in parsed_query.request_types,
                prefer_credible=parsed_query.prefer_credible,
                language=language,
            )

            logger.info(
                "event=ranking_decision article_id=%s ranking_score=%.4f keyword=%.4f semantic=%.4f credibility=%.4f recency=%.4f official=%.1f impact=%.4f matched_fields=%s",
                article.id,
                ranking.final_score,
                ranking.keyword_signal,
                ranking.semantic_signal,
                ranking.credibility_signal,
                ranking.recency_signal,
                ranking.official_signal,
                ranking.impact_signal,
                matched_fields,
            )
            ranked_articles.append(
                RankedArticleMatch(
                    article=article,
                    keyword_score=keyword_score,
                    semantic_score=semantic_score,
                    ranking_score=ranking.final_score,
                    ranking_explanation=ranking.explanation,
                    matched_fields=matched_fields,
                    article_credibility=article_credibility,
                    cluster_context=cluster_context,
                    impact_score=impact_score,
                )
            )

        ranked_articles.sort(
            key=lambda item: (item.ranking_score, item.article.published_at),
            reverse=True,
        )
        ranked_articles = ranked_articles[:limit]
        ranked_clusters = _rank_clusters_from_articles(
            ranked_articles=ranked_articles,
            language=language,
        )
        ranked_clusters.sort(key=lambda item: item.ranking_score, reverse=True)
        ranked_clusters = ranked_clusters[:limit]

        return HybridRetrievalResult(
            ranked_articles=ranked_articles,
            ranked_clusters=ranked_clusters,
            keyword_match_count=len(keyword_matches),
            semantic_match_count=len(semantic_matches),
        )


def _build_cluster_context_map(
    session: Session,
    articles: list[Article],
    language: LanguageCode = "en",
) -> dict[int, ClusterRankingContext]:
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

    grouped: dict[int, list[Article]] = {cluster_id: [] for cluster_id in cluster_ids}
    for article in cluster_articles:
        if article.cluster_id is not None:
            grouped[article.cluster_id].append(article)

    context_map: dict[int, ClusterRankingContext] = {}
    for cluster_id, cluster_items in grouped.items():
        if not cluster_items:
            continue
        cluster = clusters_by_id.get(cluster_id)
        if not cluster:
            continue
        credibility = compute_credibility(
            cluster_items,
            context_label="event cluster",
            language=language,
        )
        unique_sources = len({item.source_id for item in cluster_items if item.source_id})
        context_map[cluster_id] = ClusterRankingContext(
            cluster=cluster,
            articles=cluster_items,
            credibility=credibility,
            unique_source_count=unique_sources,
        )
    return context_map


def _rank_clusters_from_articles(
    ranked_articles: list[RankedArticleMatch],
    language: LanguageCode,
) -> list[RankedClusterMatch]:
    grouped: dict[int, list[RankedArticleMatch]] = {}
    for item in ranked_articles:
        cluster_id = item.cluster_context.cluster.id if item.cluster_context else None
        if not cluster_id:
            continue
        grouped.setdefault(cluster_id, []).append(item)

    ranked_clusters: list[RankedClusterMatch] = []
    for cluster_id, items in grouped.items():
        cluster_context = items[0].cluster_context
        if not cluster_context:
            continue

        article_score = max(item.ranking_score for item in items)
        cluster_signal = normalize_credibility_score(cluster_context.credibility.score)
        combined_score = (
            (1.0 - settings.retrieval_cluster_score_weight) * article_score
            + settings.retrieval_cluster_score_weight * cluster_signal
        )
        combined_score = round(combined_score, 4)
        matched_fields = sorted({field for item in items for field in item.matched_fields})
        explanation = _build_cluster_ranking_explanation(
            combined_score=combined_score,
            article_score=article_score,
            cluster_signal=cluster_signal,
            article_count=len(cluster_context.articles),
            unique_source_count=cluster_context.unique_source_count,
            language=language,
        )
        ranked_clusters.append(
            RankedClusterMatch(
                cluster_context=cluster_context,
                ranking_score=combined_score,
                ranking_explanation=explanation,
                matched_fields=matched_fields,
            )
        )
    return ranked_clusters


def _build_cluster_ranking_explanation(
    combined_score: float,
    article_score: float,
    cluster_signal: float,
    article_count: int,
    unique_source_count: int,
    language: LanguageCode,
) -> str:
    if is_french(language):
        return (
            f"rang_cluster={combined_score:.3f}; meilleur_rang_article={article_score:.3f}; "
            f"signal_credibilite_cluster={cluster_signal:.3f}; "
            f"nombre_articles={article_count}; "
            f"sources_uniques={unique_source_count}"
        )

    return (
        f"cluster_rank={combined_score:.3f}; top_article_rank={article_score:.3f}; "
        f"cluster_credibility_signal={cluster_signal:.3f}; "
        f"article_count={article_count}; "
        f"unique_sources={unique_source_count}"
    )
