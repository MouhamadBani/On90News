from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin, utc_now


class ClusterContradictionScoreBase(SQLModel):
    cluster_id: int = Field(foreign_key="article_clusters.id", index=True, unique=True)
    score: float = Field(default=0.0)
    label: str = Field(default="Low", max_length=24)
    explanation: str = Field(default="")
    positive_claim_count: int = Field(default=0, ge=0)
    negative_claim_count: int = Field(default=0, ge=0)
    neutral_claim_count: int = Field(default=0, ge=0)
    conflicting_source_count: int = Field(default=0, ge=0)
    evaluated_at: datetime = Field(default_factory=utc_now, index=True)


class ClusterContradictionScore(
    ClusterContradictionScoreBase, TimestampMixin, table=True
):
    __tablename__ = "cluster_contradiction_scores"

    id: int | None = Field(default=None, primary_key=True)
