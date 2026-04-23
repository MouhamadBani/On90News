from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SourceOut(BaseModel):
    id: int
    name: str
    tier: int
    is_official: bool
    domain: str | None = None


class CompanyOut(BaseModel):
    id: int
    name: str
    ticker: str | None = None


class CredibilityOut(BaseModel):
    score: float
    label: str
    explanation: str
    tier_breakdown: dict[str, int]
    official_bonus: float
    independent_source_count: int
    article_count: int


class ImpactOut(BaseModel):
    score: float
    label: str
    explanation: str
    event_type: str
    factors: dict[str, float]


class ContradictionOut(BaseModel):
    score: float
    label: str
    explanation: str
    stance_breakdown: dict[str, int]
    conflicting_source_count: int


class TimelinePointOut(BaseModel):
    id: int
    snapshot_at: datetime
    reason: str
    article_count: int
    unique_source_count: int
    official_source_count: int
    credibility_score: float
    credibility_label: str
    impact_score: float
    impact_label: str
    contradiction_score: float
    contradiction_label: str
    turning_point: str | None = None
    explanation: str


class ClusterOut(BaseModel):
    id: int
    topic: str
    summary: str | None = None
    article_count: int
    unique_source_count: int
    credibility: CredibilityOut
    impact: ImpactOut | None = None
    contradiction: ContradictionOut | None = None
    timeline_latest: TimelinePointOut | None = None


class QueryUnderstandingOut(BaseModel):
    company: str | None = None
    topic: str | None = None
    keywords: list[str] = Field(default_factory=list)
    date_intent: str | None = None
    sentiment_intent: str
    request_types: list[str]
    listed_only: bool = False
    global_scope: bool = False
    strict_official_sources: bool = False


class RetrievalDiagnosticsOut(BaseModel):
    keyword_match_count: int
    semantic_match_count: int


class MarketSnapshotOut(BaseModel):
    title: str
    summary: str
    credibility_score: float
    confidence_label: str
    total_articles: int
    unique_companies: int
    independent_sources: int
    top_companies: list[CompanyOut]
    explanation: str
    generated_at: datetime


class CompanyUniversePreviewOut(BaseModel):
    total_companies: int
    displayed_companies: int
    companies: list[CompanyOut]
    note: str


class CompanyRiskDimensionsOut(BaseModel):
    operational: float
    financial: float
    regulatory: float
    reputational: float


class CompanyRiskOut(BaseModel):
    company: CompanyOut
    score: float
    label: str
    dimensions: CompanyRiskDimensionsOut
    evidence_cluster_count: int
    explanation: str
    snapshot_at: datetime
    window_hours: int
    delta: float | None = None


class MarketCurvePointOut(BaseModel):
    timestamp: datetime
    close: float


class MarketCurveOut(BaseModel):
    symbol: str
    time_range: str
    interval: str
    source: str
    points: list[MarketCurvePointOut]
    change_percent: float
    trend: str
    as_of: datetime


class LiveSignalItemOut(BaseModel):
    id: int
    title: str
    summary: str | None = None
    url: str
    published_at: datetime
    source: SourceOut
    company: CompanyOut
    cluster_topic: str | None = None
    impact_score: float
    impact_label: str
    independent_sources: int
    credibility: CredibilityOut
    reason: str


class LiveSignalsResponse(BaseModel):
    generated_at: datetime
    last_refresh_at: datetime | None = None
    refresh_triggered: bool
    window_hours: int
    total_results: int
    results: list[LiveSignalItemOut]


class ClusterResultOut(BaseModel):
    cluster: ClusterOut
    ranking_score: float
    ranking_explanation: str
    matched_fields: list[str]


class ArticleOut(BaseModel):
    id: int
    title: str
    url: str
    summary: str | None = None
    published_at: datetime
    ingested_at: datetime
    source: SourceOut
    company: CompanyOut
    cluster_topic: str | None = None
    cluster: ClusterOut | None = None
    credibility: CredibilityOut
    ranking_score: float | None = None
    ranking_explanation: str | None = None
    matched_fields: list[str] = Field(default_factory=list)


class ArticleListResponse(BaseModel):
    total_results: int
    results: list[ArticleOut]


class CompanyListResponse(BaseModel):
    total_results: int
    results: list[CompanyOut]


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    company: str | None = Field(default=None, max_length=200)
    limit: int = Field(default=20, ge=1, le=100)
    lang: Literal["en", "fr"] = Field(default="en")


class AlertOut(BaseModel):
    id: int
    watchlist_id: int | None = None
    company_id: int | None = None
    cluster_id: int | None = None
    alert_type: str
    severity: str
    title: str
    message: str
    payload: dict | None = None
    triggered_at: datetime
    is_read: bool


class SearchResponse(BaseModel):
    query_id: int
    query: str
    normalized_query: str
    company_filter: str | None = None
    total_results: int
    results: list[ArticleOut]
    market_snapshot: MarketSnapshotOut | None = None
    company_universe_preview: CompanyUniversePreviewOut | None = None
    cluster_results: list[ClusterResultOut] = Field(default_factory=list)
    query_understanding: QueryUnderstandingOut | None = None
    retrieval_diagnostics: RetrievalDiagnosticsOut | None = None
    company_risk: list[CompanyRiskOut] = Field(default_factory=list)
    generated_alerts: list[AlertOut] = Field(default_factory=list)
    created_at: datetime


class AlertListResponse(BaseModel):
    total_results: int
    results: list[AlertOut]


class WatchlistItemOut(BaseModel):
    id: int
    entity_type: str
    entity_value: str
    is_active: bool
    created_at: datetime


class WatchlistOut(BaseModel):
    id: int
    name: str
    owner_key: str | None = None
    is_active: bool
    created_at: datetime
    items: list[WatchlistItemOut] = Field(default_factory=list)


class WatchlistListResponse(BaseModel):
    total_results: int
    results: list[WatchlistOut]


class WatchlistCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    owner_key: str | None = Field(default=None, max_length=120)


class WatchlistAddItemRequest(BaseModel):
    entity_type: Literal["company", "topic"] = Field(default="company")
    entity_value: str = Field(min_length=1, max_length=200)


class ClusterTimelineResponse(BaseModel):
    cluster_id: int
    topic: str | None = None
    total_snapshots: int
    timeline: list[TimelinePointOut]


class CompanyRiskResponse(BaseModel):
    company_risk: CompanyRiskOut | None = None
    timeline: list[CompanyRiskOut] = Field(default_factory=list)
