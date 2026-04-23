from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin


class WatchlistItemBase(SQLModel):
    watchlist_id: int = Field(foreign_key="watchlists.id", index=True)
    entity_type: str = Field(default="company", max_length=32, index=True)
    entity_value: str = Field(max_length=200, index=True)
    normalized_entity_value: str = Field(max_length=200, index=True)
    is_active: bool = Field(default=True, index=True)


class WatchlistItem(WatchlistItemBase, TimestampMixin, table=True):
    __tablename__ = "watchlist_items"

    id: int | None = Field(default=None, primary_key=True)
