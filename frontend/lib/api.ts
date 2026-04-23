import type {
  AlertListResponse,
  BriefRequest,
  BriefingResponse,
  ClusterTimelineResponse,
  ClusterBriefRequest,
  CompanyListResponse,
  CompanyRiskResponse,
  LiveSignalsResponse,
  MarketCurveResponse,
  SearchRequest,
  SearchResponse,
  Watchlist,
  WatchlistAddItemRequest,
  WatchlistCreateRequest,
  WatchlistItem,
  WatchlistListResponse
} from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });

  if (!response.ok) {
    const payload = await response.text();
    throw new Error(payload || `API request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export async function searchArticles(payload: SearchRequest): Promise<SearchResponse> {
  return request<SearchResponse>("/search", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function generateBrief(payload: BriefRequest): Promise<BriefingResponse> {
  return request<BriefingResponse>("/brief", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function generateClusterBrief(
  clusterId: number,
  payload: ClusterBriefRequest
): Promise<BriefingResponse> {
  return request<BriefingResponse>(`/brief/cluster/${clusterId}`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function fetchMarketCurve(params?: {
  symbol?: string;
  range?: string;
  interval?: string;
}): Promise<MarketCurveResponse> {
  const searchParams = new URLSearchParams();
  if (params?.symbol) {
    searchParams.set("symbol", params.symbol);
  }
  if (params?.range) {
    searchParams.set("range", params.range);
  }
  if (params?.interval) {
    searchParams.set("interval", params.interval);
  }

  const query = searchParams.toString();
  return request<MarketCurveResponse>(`/market/curve${query ? `?${query}` : ""}`);
}

export async function fetchCompanies(params?: {
  search?: string;
  listedOnly?: boolean;
  limit?: number;
  offset?: number;
}): Promise<CompanyListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.search) {
    searchParams.set("search", params.search);
  }
  searchParams.set("listed_only", params?.listedOnly === false ? "false" : "true");
  if (typeof params?.limit === "number") {
    searchParams.set("limit", String(params.limit));
  }
  if (typeof params?.offset === "number") {
    searchParams.set("offset", String(params.offset));
  }

  const query = searchParams.toString();
  return request<CompanyListResponse>(`/companies${query ? `?${query}` : ""}`);
}

export async function fetchSignals(params?: {
  limit?: number;
  refresh?: boolean;
  forceRefresh?: boolean;
  lang?: "en" | "fr";
}): Promise<LiveSignalsResponse> {
  const searchParams = new URLSearchParams();
  if (typeof params?.limit === "number") {
    searchParams.set("limit", String(params.limit));
  }
  if (typeof params?.refresh === "boolean") {
    searchParams.set("refresh", params.refresh ? "true" : "false");
  }
  if (typeof params?.forceRefresh === "boolean") {
    searchParams.set("force_refresh", params.forceRefresh ? "true" : "false");
  }
  if (params?.lang) {
    searchParams.set("lang", params.lang);
  }

  const query = searchParams.toString();
  return request<LiveSignalsResponse>(`/signals${query ? `?${query}` : ""}`);
}

export async function fetchClusterTimeline(
  clusterId: number,
  params?: { limit?: number }
): Promise<ClusterTimelineResponse> {
  const searchParams = new URLSearchParams();
  if (typeof params?.limit === "number") {
    searchParams.set("limit", String(params.limit));
  }
  const query = searchParams.toString();
  return request<ClusterTimelineResponse>(
    `/clusters/${clusterId}/timeline${query ? `?${query}` : ""}`
  );
}

export async function fetchCompanyRisk(
  companyId: number,
  params?: { recompute?: boolean; historyLimit?: number }
): Promise<CompanyRiskResponse> {
  const searchParams = new URLSearchParams();
  if (typeof params?.recompute === "boolean") {
    searchParams.set("recompute", params.recompute ? "true" : "false");
  }
  if (typeof params?.historyLimit === "number") {
    searchParams.set("history_limit", String(params.historyLimit));
  }
  const query = searchParams.toString();
  return request<CompanyRiskResponse>(
    `/risk/companies/${companyId}${query ? `?${query}` : ""}`
  );
}

export async function fetchWatchlists(params?: {
  ownerKey?: string;
  includeInactive?: boolean;
}): Promise<WatchlistListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.ownerKey) {
    searchParams.set("owner_key", params.ownerKey);
  }
  if (typeof params?.includeInactive === "boolean") {
    searchParams.set("include_inactive", params.includeInactive ? "true" : "false");
  }
  const query = searchParams.toString();
  return request<WatchlistListResponse>(`/watchlists${query ? `?${query}` : ""}`);
}

export async function createWatchlist(
  payload: WatchlistCreateRequest
): Promise<Watchlist> {
  return request<Watchlist>("/watchlists", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function addWatchlistItem(
  watchlistId: number,
  payload: WatchlistAddItemRequest
): Promise<WatchlistItem> {
  return request<WatchlistItem>(`/watchlists/${watchlistId}/items`, {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function fetchWatchlistAlerts(
  watchlistId: number,
  params?: { limit?: number; unreadOnly?: boolean }
): Promise<AlertListResponse> {
  const searchParams = new URLSearchParams();
  if (typeof params?.limit === "number") {
    searchParams.set("limit", String(params.limit));
  }
  if (typeof params?.unreadOnly === "boolean") {
    searchParams.set("unread_only", params.unreadOnly ? "true" : "false");
  }
  const query = searchParams.toString();
  return request<AlertListResponse>(
    `/watchlists/${watchlistId}/alerts${query ? `?${query}` : ""}`
  );
}

export async function fetchAlerts(params?: {
  limit?: number;
  unreadOnly?: boolean;
}): Promise<AlertListResponse> {
  const searchParams = new URLSearchParams();
  if (typeof params?.limit === "number") {
    searchParams.set("limit", String(params.limit));
  }
  if (typeof params?.unreadOnly === "boolean") {
    searchParams.set("unread_only", params.unreadOnly ? "true" : "false");
  }
  const query = searchParams.toString();
  return request<AlertListResponse>(`/alerts${query ? `?${query}` : ""}`);
}
