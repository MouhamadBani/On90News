from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin


class WatchlistBase(SQLModel):
    name: str = Field(index=True, max_length=120)
    normalized_name: str = Field(index=True)
    owner_key: str | None = Field(default=None, max_length=120, index=True)
    is_active: bool = Field(default=True, index=True)


class Watchlist(WatchlistBase, TimestampMixin, table=True):
    __tablename__ = "watchlists"

    id: int | None = Field(default=None, primary_key=True)
