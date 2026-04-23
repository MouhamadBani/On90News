export type Source = {
  id: number;
  name: string;
  tier: number;
  is_official: boolean;
  domain?: string | null;
};

export type Company = {
  id: number;
  name: string;
  ticker?: string | null;
};

export type Credibility = {
  score: number;
  label: "Low" | "Moderate" | "High" | "Very High";
  explanation: string;
  tier_breakdown: {
    tier_1: number;
    tier_2: number;
    tier_3: number;
  };
  official_bonus: number;
  independent_source_count: number;
  article_count: number;
};

export type Impact = {
  score: number;
  label: "Low" | "Medium" | "High" | "Critical";
  explanation: string;
  event_type: string;
  factors: Record<string, number>;
};

export type Contradiction = {
  score: number;
  label: "Low" | "Moderate" | "High";
  explanation: string;
  stance_breakdown: {
    positive: number;
    negative: number;
    neutral: number;
  };
  conflicting_source_count: number;
};

export type TimelinePoint = {
  id: number;
  snapshot_at: string;
  reason: string;
  article_count: number;
  unique_source_count: number;
  official_source_count: number;
  credibility_score: number;
  credibility_label: string;
  impact_score: number;
  impact_label: string;
  contradiction_score: number;
  contradiction_label: string;
  turning_point?: string | null;
  explanation: string;
};

export type Cluster = {
  id: number;
  topic: string;
  summary?: string | null;
  article_count: number;
  unique_source_count: number;
  credibility: Credibility;
  impact?: Impact | null;
  contradiction?: Contradiction | null;
  timeline_latest?: TimelinePoint | null;
};

export type ClusterResult = {
  cluster: Cluster;
  ranking_score: number;
  ranking_explanation: string;
  matched_fields: string[];
};

export type QueryUnderstanding = {
  company?: string | null;
  topic?: string | null;
  keywords: string[];
  date_intent?: string | null;
  sentiment_intent: string;
  request_types: string[];
  listed_only: boolean;
  global_scope: boolean;
  strict_official_sources: boolean;
};

export type RetrievalDiagnostics = {
  keyword_match_count: number;
  semantic_match_count: number;
};

export type MarketSnapshot = {
  title: string;
  summary: string;
  credibility_score: number;
  confidence_label: "Low" | "Moderate" | "High" | "Very High";
  total_articles: number;
  unique_companies: number;
  independent_sources: number;
  top_companies: Company[];
  explanation: string;
  generated_at: string;
};

export type CompanyUniversePreview = {
  total_companies: number;
  displayed_companies: number;
  companies: Company[];
  note: string;
};

export type CompanyRiskDimensions = {
  operational: number;
  financial: number;
  regulatory: number;
  reputational: number;
};

export type CompanyRisk = {
  company: Company;
  score: number;
  label: "Low" | "Medium" | "High" | "Critical";
  dimensions: CompanyRiskDimensions;
  evidence_cluster_count: number;
  explanation: string;
  snapshot_at: string;
  window_hours: number;
  delta?: number | null;
};

export type AlertEvent = {
  id: number;
  watchlist_id?: number | null;
  company_id?: number | null;
  cluster_id?: number | null;
  alert_type: string;
  severity: string;
  title: string;
  message: string;
  payload?: Record<string, unknown> | null;
  triggered_at: string;
  is_read: boolean;
};

export type MarketCurvePoint = {
  timestamp: string;
  close: number;
};

export type MarketCurveResponse = {
  symbol: string;
  time_range: string;
  interval: string;
  source: string;
  points: MarketCurvePoint[];
  change_percent: number;
  trend: "up" | "down" | "flat";
  as_of: string;
};

export type LiveSignalItem = {
  id: number;
  title: string;
  summary?: string | null;
  url: string;
  published_at: string;
  source: Source;
  company: Company;
  cluster_topic?: string | null;
  impact_score: number;
  impact_label: "Low" | "Moderate" | "High" | "Very High";
  independent_sources: number;
  credibility: Credibility;
  reason: string;
};

export type LiveSignalsResponse = {
  generated_at: string;
  last_refresh_at?: string | null;
  refresh_triggered: boolean;
  window_hours: number;
  total_results: number;
  results: LiveSignalItem[];
};

export type ArticleResult = {
  id: number;
  title: string;
  url: string;
  summary?: string | null;
  published_at: string;
  ingested_at: string;
  source: Source;
  company: Company;
  cluster_topic?: string | null;
  cluster?: Cluster | null;
  credibility: Credibility;
  ranking_score?: number | null;
  ranking_explanation?: string | null;
  matched_fields?: string[];
};

export type SearchRequest = {
  query: string;
  company?: string;
  limit?: number;
  lang?: "en" | "fr";
};

export type SearchResponse = {
  query_id: number;
  query: string;
  normalized_query: string;
  company_filter?: string | null;
  total_results: number;
  results: ArticleResult[];
  market_snapshot?: MarketSnapshot | null;
  company_universe_preview?: CompanyUniversePreview | null;
  cluster_results?: ClusterResult[];
  query_understanding?: QueryUnderstanding | null;
  retrieval_diagnostics?: RetrievalDiagnostics | null;
  company_risk?: CompanyRisk[];
  generated_alerts?: AlertEvent[];
  created_at: string;
};

export type CompanyListResponse = {
  total_results: number;
  results: Company[];
};

export type CompanyRiskResponse = {
  company_risk?: CompanyRisk | null;
  timeline: CompanyRisk[];
};

export type ClusterTimelineResponse = {
  cluster_id: number;
  topic?: string | null;
  total_snapshots: number;
  timeline: TimelinePoint[];
};

export type WatchlistItem = {
  id: number;
  entity_type: "company" | "topic";
  entity_value: string;
  is_active: boolean;
  created_at: string;
};

export type Watchlist = {
  id: number;
  name: string;
  owner_key?: string | null;
  is_active: boolean;
  created_at: string;
  items: WatchlistItem[];
};

export type WatchlistListResponse = {
  total_results: number;
  results: Watchlist[];
};

export type WatchlistCreateRequest = {
  name: string;
  owner_key?: string;
};

export type WatchlistAddItemRequest = {
  entity_type: "company" | "topic";
  entity_value: string;
};

export type AlertListResponse = {
  total_results: number;
  results: AlertEvent[];
};

export type BriefRequest = {
  query: string;
  company?: string;
  limit?: number;
  evidence_limit?: number;
  ingest_fresh_data?: boolean;
  lang?: "en" | "fr";
};

export type ClusterBriefRequest = {
  evidence_limit?: number;
  query_context?: string;
  lang?: "en" | "fr";
};

export type BriefEvidenceItem = {
  article_id: number;
  title: string;
  source: string;
  source_tier: number;
  is_official_source: boolean;
  published_at: string;
  url: string;
  cluster_id?: number | null;
  cluster_topic?: string | null;
  credibility_score: number;
  ranking_score?: number | null;
  matched_reason: string;
  snippet?: string | null;
};

export type SourceBreakdown = {
  tier_1: number;
  tier_2: number;
  tier_3: number;
  independent_sources: number;
  official_sources: number;
  total_evidence_items: number;
};

export type BriefSummary = {
  headline: string;
  executive_summary: string;
  key_signals: string[];
  credibility_assessment: string;
  evidence_highlights: string[];
  uncertainty_note?: string | null;
};

export type BriefingResponse = {
  briefing_type: string;
  query?: string | null;
  cluster_id?: number | null;
  cluster_topic?: string | null;
  confidence_label: "Low" | "Moderate" | "High" | "Very High";
  summary: BriefSummary;
  evidence_items: BriefEvidenceItem[];
  source_breakdown: SourceBreakdown;
  weak_evidence: boolean;
  conflicting_evidence: boolean;
  generated_at: string;
};
