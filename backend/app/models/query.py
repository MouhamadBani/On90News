from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin


class QueryBase(SQLModel):
    query_text: str
    normalized_query: str = Field(index=True)
    company_filter: str | None = Field(default=None, index=True)
    results_count: int = Field(default=0, ge=0)


class Query(QueryBase, TimestampMixin, table=True):
    __tablename__ = "queries"

    id: int | None = Field(default=None, primary_key=True)

