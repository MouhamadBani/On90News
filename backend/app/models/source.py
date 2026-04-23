from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.article import Article


class SourceBase(SQLModel):
    name: str = Field(index=True)
    normalized_name: str = Field(index=True, unique=True)
    domain: str | None = Field(default=None)
    tier: int = Field(default=2, ge=1, le=3, index=True)
    is_official: bool = Field(default=False, index=True)


class Source(SourceBase, TimestampMixin, table=True):
    __tablename__ = "sources"

    id: int | None = Field(default=None, primary_key=True)
    articles: list["Article"] = Relationship(back_populates="source")

