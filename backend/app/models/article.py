from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, Relationship, SQLModel

from app.models.base import TimestampMixin, utc_now

if TYPE_CHECKING:
    from app.models.article_cluster import ArticleCluster
    from app.models.company import Company
    from app.models.credibility_score import CredibilityScore
    from app.models.source import Source


class ArticleBase(SQLModel):
    title: str = Field(index=True)
    normalized_title: str = Field(index=True)
    normalized_text: str = Field(default="", index=True)
    summary: str | None = Field(default=None)
    url: str = Field(index=True, unique=True)
    published_at: datetime = Field(index=True)
    ingested_at: datetime = Field(default_factory=utc_now, index=True)


class Article(ArticleBase, TimestampMixin, table=True):
    __tablename__ = "articles"
    __table_args__ = (
        UniqueConstraint(
            "source_id",
            "normalized_title",
            "published_at",
            name="uq_article_source_title_published",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    source_id: int = Field(foreign_key="sources.id", index=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    cluster_id: int | None = Field(default=None, foreign_key="article_clusters.id", index=True)

    source: "Source" = Relationship(back_populates="articles")
    company: "Company" = Relationship(back_populates="articles")
    cluster: "ArticleCluster" = Relationship(back_populates="articles")
    credibility_score: "CredibilityScore" = Relationship(
        back_populates="article",
        sa_relationship_kwargs={"uselist": False},
    )
