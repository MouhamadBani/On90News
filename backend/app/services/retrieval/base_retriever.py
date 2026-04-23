from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from sqlmodel import Session

from app.services.query.query_models import ParsedQuery


@dataclass
class RetrieverMatch:
    article_id: int
    score: float
    matched_fields: list[str] = field(default_factory=list)
    explanation: str = ""


class BaseRetriever(ABC):
    retriever_name: str = "base-retriever"

    @abstractmethod
    def retrieve(
        self,
        session: Session,
        parsed_query: ParsedQuery,
        limit: int,
        company_filter: str | None = None,
    ) -> list[RetrieverMatch]:
        """
        Return scored article-level matches for the parsed query.
        """

