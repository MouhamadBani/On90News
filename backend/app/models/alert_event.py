from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin, utc_now


class AlertEventBase(SQLModel):
    watchlist_id: int | None = Field(default=None, foreign_key="watchlists.id", index=True)
    company_id: int | None = Field(default=None, foreign_key="companies.id", index=True)
    cluster_id: int | None = Field(
        default=None, foreign_key="article_clusters.id", index=True
    )
    alert_type: str = Field(max_length=48, index=True)
    severity: str = Field(default="medium", max_length=24, index=True)
    title: str = Field(max_length=200)
    message: str = Field(default="")
    payload_json: str | None = Field(default=None)
    triggered_at: datetime = Field(default_factory=utc_now, index=True)
    is_read: bool = Field(default=False, index=True)


class AlertEvent(AlertEventBase, TimestampMixin, table=True):
    __tablename__ = "alert_events"

    id: int | None = Field(default=None, primary_key=True)
