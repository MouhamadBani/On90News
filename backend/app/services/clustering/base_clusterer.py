from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Protocol, Sequence


class ClusterableArticle(Protocol):
    id: int | None
    title: str
    summary: str | None
    normalized_title: str
    normalized_text: str
    published_at: object
    source_id: int
    company_id: int
    cluster_id: int | None


@dataclass
class ClusterSimilarityBreakdown:
    title_similarity: float
    text_similarity: float
    keyword_overlap: float
    combined_similarity: float
    matched_article_id: int | None


@dataclass
class ClusterAssignmentResult:
    article_id: int
    cluster_id: int
    assigned_existing: bool
    similarity: float
    cluster_topic: str
    unique_source_count: int
    article_count: int


class BaseClusterer(ABC):
    clusterer_name: str = "base-clusterer"

    @abstractmethod
    def compare_article_to_cluster(
        self,
        article: ClusterableArticle,
        cluster_articles: Sequence[ClusterableArticle],
    ) -> ClusterSimilarityBreakdown:
        """
        Compare one article against an existing cluster and return a scored breakdown.
        """

