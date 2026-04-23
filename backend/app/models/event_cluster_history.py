from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin, utc_now


class EventClusterHistoryBase(SQLModel):
    cluster_id: int = Field(foreign_key="article_clusters.id", index=True)
    snapshot_at: datetime = Field(default_factory=utc_now, index=True)
    reason: str = Field(default="ingestion", max_length=40, index=True)
    article_count: int = Field(default=0, ge=0)
    unique_source_count: int = Field(default=0, ge=0)
    official_source_count: int = Field(default=0, ge=0)
    credibility_score: float = Field(default=0.0)
    credibility_label: str = Field(default="Low", max_length=24)
    impact_score: float = Field(default=0.0)
    impact_label: str = Field(default="Low", max_length=24)
    contradiction_score: float = Field(default=0.0)
    contradiction_label: str = Field(default="Low", max_length=24)
    turning_point: str | None = Field(default=None, max_length=64, index=True)
    explanation: str = Field(default="")


class EventClusterHistory(EventClusterHistoryBase, TimestampMixin, table=True):
    __tablename__ = "event_cluster_history"

    id: int | None = Field(default=None, primary_key=True)
