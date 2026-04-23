from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class BriefRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    company: str | None = Field(default=None, max_length=200)
    limit: int = Field(default=20, ge=1, le=100)
    evidence_limit: int = Field(default=8, ge=3, le=20)
    lang: Literal["en", "fr"] = Field(default="en")
    ingest_fresh_data: bool = Field(
        default=True,
        description="When true, run provider ingestion before retrieval for the briefing query.",
    )


class ClusterBriefRequest(BaseModel):
    evidence_limit: int = Field(default=8, ge=3, le=20)
    query_context: str | None = Field(default=None, max_length=300)
    lang: Literal["en", "fr"] = Field(default="en")


class EvidenceItem(BaseModel):
    article_id: int
    title: str
    source: str
    source_tier: int
    is_official_source: bool
    published_at: datetime
    url: str
    cluster_id: int | None = None
    cluster_topic: str | None = None
    credibility_score: float
    ranking_score: float | None = None
    matched_reason: str
    snippet: str | None = None


class SourceBreakdown(BaseModel):
    tier_1: int
    tier_2: int
    tier_3: int
    independent_sources: int
    official_sources: int
    total_evidence_items: int


class BriefSummary(BaseModel):
    headline: str
    executive_summary: str
    key_signals: list[str]
    credibility_assessment: str
    evidence_highlights: list[str]
    uncertainty_note: str | None = None


class BriefingResponse(BaseModel):
    briefing_type: str
    query: str | None = None
    cluster_id: int | None = None
    cluster_topic: str | None = None
    confidence_label: str
    summary: BriefSummary
    evidence_items: list[EvidenceItem]
    source_breakdown: SourceBreakdown
    weak_evidence: bool
    conflicting_evidence: bool
    generated_at: datetime
