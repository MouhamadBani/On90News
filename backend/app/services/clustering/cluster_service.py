import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlmodel import Session, select

from app.core.config import settings
from app.core.text import normalize_text
from app.models import Article, ArticleCluster
from app.services.clustering.base_clusterer import (
    BaseClusterer,
    ClusterAssignmentResult,
    ClusterSimilarityBreakdown,
)
from app.services.clustering.similarity import (
    cosine_similarity,
    keyword_jaccard_similarity,
    sequence_similarity,
    tokenize_for_similarity,
)

logger = logging.getLogger(__name__)


class LexicalHybridClusterer(BaseClusterer):
    """
    MVP lexical/hybrid clusterer.

    Designed for replacement/extension with embedding-backed strategies.
    """

    clusterer_name = "lexical-hybrid-v1"

    def compare_article_to_cluster(
        self,
        article: Article,
        cluster_articles: Sequence[Article],
    ) -> ClusterSimilarityBreakdown:
        if not cluster_articles:
            return ClusterSimilarityBreakdown(
                title_similarity=0.0,
                text_similarity=0.0,
                keyword_overlap=0.0,
                combined_similarity=0.0,
                matched_article_id=None,
            )

        best: ClusterSimilarityBreakdown | None = None
        for candidate in cluster_articles:
            breakdown = self._compare_pair(article, candidate)
            if not best or breakdown.combined_similarity > best.combined_similarity:
                best = breakdown

        return best if best else ClusterSimilarityBreakdown(
            title_similarity=0.0,
            text_similarity=0.0,
            keyword_overlap=0.0,
            combined_similarity=0.0,
            matched_article_id=None,
        )

    def _compare_pair(self, article: Article, candidate: Article) -> ClusterSimilarityBreakdown:
        article_title = article.normalized_title
        candidate_title = candidate.normalized_title

        article_text = article.normalized_text or article.normalized_title
        candidate_text = candidate.normalized_text or candidate.normalized_title

        title_similarity = sequence_similarity(article_title, candidate_title)
        text_similarity = cosine_similarity(
            tokenize_for_similarity(article_text),
            tokenize_for_similarity(candidate_text),
        )
        keyword_overlap = keyword_jaccard_similarity(
            tokenize_for_similarity(article_text),
            tokenize_for_similarity(candidate_text),
        )

        combined = (
            settings.clustering_title_similarity_weight * title_similarity
            + settings.clustering_text_similarity_weight * text_similarity
            + settings.clustering_keyword_overlap_weight * keyword_overlap
        )
        return ClusterSimilarityBreakdown(
            title_similarity=title_similarity,
            text_similarity=text_similarity,
            keyword_overlap=keyword_overlap,
            combined_similarity=round(combined, 4),
            matched_article_id=candidate.id,
        )


def assign_article_to_cluster(
    session: Session,
    article: Article,
    clusterer: BaseClusterer | None = None,
) -> ClusterAssignmentResult:
    active_clusterer = clusterer or LexicalHybridClusterer()
    cluster_articles_map = _fetch_candidate_cluster_articles(session=session, article=article)
    candidate_cluster_ids = list(cluster_articles_map.keys())

    logger.info(
        "event=clustering_started article_id=%s company_id=%s candidates=%s clusterer=%s",
        article.id,
        article.company_id,
        len(candidate_cluster_ids),
        active_clusterer.clusterer_name,
    )

    if not candidate_cluster_ids:
        return _create_new_cluster_for_article(session=session, article=article)

    candidate_clusters = session.exec(
        select(ArticleCluster).where(ArticleCluster.id.in_(candidate_cluster_ids))
    ).all()
    clusters_by_id = {cluster.id: cluster for cluster in candidate_clusters}

    best_cluster_id: int | None = None
    best_similarity = -1.0
    best_breakdown: ClusterSimilarityBreakdown | None = None

    for cluster_id, cluster_articles in cluster_articles_map.items():
        breakdown = active_clusterer.compare_article_to_cluster(article, cluster_articles)
        logger.info(
            "event=cluster_article_compared article_id=%s cluster_id=%s similarity=%.4f title_similarity=%.4f text_similarity=%.4f keyword_overlap=%.4f matched_article_id=%s",
            article.id,
            cluster_id,
            breakdown.combined_similarity,
            breakdown.title_similarity,
            breakdown.text_similarity,
            breakdown.keyword_overlap,
            breakdown.matched_article_id,
        )
        if breakdown.combined_similarity > best_similarity:
            best_similarity = breakdown.combined_similarity
            best_cluster_id = cluster_id
            best_breakdown = breakdown

    if (
        best_cluster_id
        and best_breakdown
        and best_breakdown.combined_similarity >= settings.clustering_assignment_threshold
    ):
        target_cluster = clusters_by_id.get(best_cluster_id)
        if not target_cluster:
            return _create_new_cluster_for_article(session=session, article=article)

        article.cluster_id = best_cluster_id
        cluster_articles = cluster_articles_map[best_cluster_id] + [article]
        source_count = _unique_source_count(cluster_articles)
        logger.info(
            "event=cluster_assigned article_id=%s cluster_id=%s similarity=%.4f unique_sources=%s article_count=%s",
            article.id,
            best_cluster_id,
            best_breakdown.combined_similarity,
            source_count,
            len(cluster_articles),
        )
        return ClusterAssignmentResult(
            article_id=article.id or 0,
            cluster_id=best_cluster_id,
            assigned_existing=True,
            similarity=best_breakdown.combined_similarity,
            cluster_topic=target_cluster.topic,
            unique_source_count=source_count,
            article_count=len(cluster_articles),
        )

    return _create_new_cluster_for_article(session=session, article=article)


def _fetch_candidate_cluster_articles(
    session: Session,
    article: Article,
) -> dict[int, list[Article]]:
    window_start = _published_utc(article.published_at) - timedelta(
        days=settings.clustering_candidate_window_days
    )
    candidates = session.exec(
        select(Article).where(
            Article.company_id == article.company_id,
            Article.id != article.id,
            Article.cluster_id.is_not(None),
            Article.published_at >= window_start,
        )
    ).all()

    grouped: dict[int, list[Article]] = defaultdict(list)
    for candidate in candidates:
        if candidate.cluster_id is None:
            continue
        grouped[candidate.cluster_id].append(candidate)
    return grouped


def _create_new_cluster_for_article(
    session: Session,
    article: Article,
) -> ClusterAssignmentResult:
    topic = _build_cluster_topic(article)
    normalized_topic = _build_unique_topic_key(session=session, topic=topic)
    cluster = ArticleCluster(
        topic=topic,
        normalized_topic=normalized_topic,
        summary=article.summary,
    )
    session.add(cluster)
    session.flush()

    article.cluster_id = cluster.id
    source_count = 1
    logger.info(
        "event=cluster_created article_id=%s cluster_id=%s topic=%s unique_sources=%s",
        article.id,
        cluster.id,
        cluster.topic,
        source_count,
    )
    return ClusterAssignmentResult(
        article_id=article.id or 0,
        cluster_id=cluster.id or 0,
        assigned_existing=False,
        similarity=0.0,
        cluster_topic=cluster.topic,
        unique_source_count=source_count,
        article_count=1,
    )


def _build_cluster_topic(article: Article) -> str:
    candidate = article.title.strip()
    words = candidate.split()
    clipped = " ".join(words[:10]).strip()
    if clipped:
        return clipped
    return f"Company Event {article.company_id}"


def _build_unique_topic_key(session: Session, topic: str) -> str:
    base_key = normalize_text(topic).replace(" ", "-")
    base_key = base_key if base_key else "event-cluster"
    candidate = base_key
    suffix = 1
    while session.exec(
        select(ArticleCluster.id).where(ArticleCluster.normalized_topic == candidate)
    ).first():
        suffix += 1
        candidate = f"{base_key}-{suffix}"
    return candidate


def _unique_source_count(articles: Sequence[Article]) -> int:
    return len({article.source_id for article in articles if article.source_id})


def _published_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
