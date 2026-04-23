from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.article import Article


class CredibilityScoreBase(SQLModel):
    article_id: int = Field(foreign_key="articles.id", index=True, unique=True)
    score: float = Field(default=0.0)
    label: str = Field(default="Low")
    explanation: str
    tier1_count: int = Field(default=0)
    tier2_count: int = Field(default=0)
    tier3_count: int = Field(default=0)
    official_bonus: float = Field(default=0.0)


class CredibilityScore(CredibilityScoreBase, TimestampMixin, table=True):
    __tablename__ = "credibility_scores"

    id: int | None = Field(default=None, primary_key=True)
    article: "Article" = Relationship(back_populates="credibility_score")

