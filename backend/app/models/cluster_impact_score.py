from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin, utc_now


class ClusterImpactScoreBase(SQLModel):
    cluster_id: int = Field(foreign_key="article_clusters.id", index=True, unique=True)
    score: float = Field(default=0.0)
    label: str = Field(default="Low", max_length=24)
    explanation: str = Field(default="")
    event_type: str = Field(default="general", max_length=48, index=True)
    event_type_signal: float = Field(default=0.0)
    prominence_signal: float = Field(default=0.0)
    affected_entities_signal: float = Field(default=0.0)
    severity_signal: float = Field(default=0.0)
    official_signal: float = Field(default=0.0)
    systemic_signal: float = Field(default=0.0)
    recency_signal: float = Field(default=0.0)
    evaluated_at: datetime = Field(default_factory=utc_now, index=True)


class ClusterImpactScore(ClusterImpactScoreBase, TimestampMixin, table=True):
    __tablename__ = "cluster_impact_scores"

    id: int | None = Field(default=None, primary_key=True)
