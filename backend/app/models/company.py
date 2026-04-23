from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship, SQLModel

from app.models.base import TimestampMixin

if TYPE_CHECKING:
    from app.models.article import Article


class CompanyBase(SQLModel):
    name: str = Field(index=True)
    normalized_name: str = Field(index=True, unique=True)
    ticker: str | None = Field(default=None, index=True)


class Company(CompanyBase, TimestampMixin, table=True):
    __tablename__ = "companies"

    id: int | None = Field(default=None, primary_key=True)
    articles: list["Article"] = Relationship(back_populates="company")

