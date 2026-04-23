from datetime import datetime

from pydantic import BaseModel, Field


class DateIntent(BaseModel):
    label: str
    start_at: datetime | None = None
    end_at: datetime | None = None


class ParsedQuery(BaseModel):
    raw_query: str
    normalized_query: str
    company: str | None = None
    topic: str | None = None
    topic_terms: list[str] = Field(default_factory=list)
    research_keywords: list[str] = Field(default_factory=list)
    exact_phrases: list[str] = Field(default_factory=list)
    date_intent: DateIntent | None = None
    sentiment_intent: str = "neutral"
    request_types: list[str] = Field(default_factory=list)
    tokens: list[str] = Field(default_factory=list)
    prefer_official: bool = False
    prefer_credible: bool = False
    listed_only: bool = False
    global_scope: bool = False
    strict_official_sources: bool = False
