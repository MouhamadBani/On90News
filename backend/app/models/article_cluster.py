from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.article import Article


class ArticleClusterBase(SQLModel):
    topic: str = Field(index=True)
    normalized_topic: str = Field(index=True, unique=True)
    summary: str | None = Field(default=None)


class ArticleCluster(ArticleClusterBase, TimestampMixin, table=True):
    __tablename__ = "article_clusters"

    id: int | None = Field(default=None, primary_key=True)
    articles: list["Article"] = Relationship(back_populates="cluster")

