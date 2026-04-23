import os


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_csv(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    app_name: str = os.getenv("APP_NAME", "One90News API")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./one90news.db")
    seed_on_startup: bool = _env_bool("SEED_ON_STARTUP", True)
    db_pool_size: int = int(os.getenv("DB_POOL_SIZE", "10"))
    db_max_overflow: int = int(os.getenv("DB_MAX_OVERFLOW", "20"))
    db_pool_recycle_seconds: int = int(os.getenv("DB_POOL_RECYCLE_SECONDS", "1800"))
    db_pool_pre_ping: bool = _env_bool("DB_POOL_PRE_PING", True)
    cors_origins: list[str] = _env_csv(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    )
    cors_origin_regex: str | None = (
        os.getenv("CORS_ORIGIN_REGEX")
        or r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$|^https://([a-zA-Z0-9-]+\.)*vercel\.app$"
    )
    cors_allow_credentials: bool = _env_bool("CORS_ALLOW_CREDENTIALS", True)
    ingestion_providers: list[str] = _env_csv("INGESTION_PROVIDERS", "newsapi,mock")
    ingestion_fallback_to_mock: bool = _env_bool("INGESTION_FALLBACK_TO_MOCK", True)
    ingestion_max_articles_per_provider: int = int(
        os.getenv("INGESTION_MAX_ARTICLES_PER_PROVIDER", "20")
    )
    ingestion_similarity_threshold: float = float(
        os.getenv("INGESTION_SIMILARITY_THRESHOLD", "0.94")
    )
    clustering_assignment_threshold: float = float(
        os.getenv("CLUSTERING_ASSIGNMENT_THRESHOLD", "0.45")
    )
    clustering_title_similarity_weight: float = float(
        os.getenv("CLUSTERING_TITLE_WEIGHT", "0.45")
    )
    clustering_text_similarity_weight: float = float(
        os.getenv("CLUSTERING_TEXT_WEIGHT", "0.35")
    )
    clustering_keyword_overlap_weight: float = float(
        os.getenv("CLUSTERING_KEYWORD_WEIGHT", "0.20")
    )
    clustering_candidate_window_days: int = int(
        os.getenv("CLUSTERING_CANDIDATE_WINDOW_DAYS", "120")
    )
    keyword_weight: float = float(os.getenv("KEYWORD_WEIGHT", "0.32"))
    semantic_weight: float = float(os.getenv("SEMANTIC_WEIGHT", "0.28"))
    credibility_weight: float = float(os.getenv("CREDIBILITY_WEIGHT", "0.22"))
    recency_weight: float = float(os.getenv("RECENCY_WEIGHT", "0.13"))
    official_weight: float = float(os.getenv("OFFICIAL_WEIGHT", "0.05"))
    retrieval_keyword_min_score: float = float(
        os.getenv("RETRIEVAL_KEYWORD_MIN_SCORE", "0.08")
    )
    retrieval_semantic_min_score: float = float(
        os.getenv("RETRIEVAL_SEMANTIC_MIN_SCORE", "0.10")
    )
    retrieval_candidate_pool_size: int = int(
        os.getenv("RETRIEVAL_CANDIDATE_POOL_SIZE", "350")
    )
    retrieval_cluster_score_weight: float = float(
        os.getenv("RETRIEVAL_CLUSTER_SCORE_WEIGHT", "0.40")
    )
    ranking_include_impact: bool = _env_bool("RANKING_INCLUDE_IMPACT", False)
    ranking_impact_weight: float = float(os.getenv("RANKING_IMPACT_WEIGHT", "0.0"))
    search_listed_companies_default: bool = _env_bool(
        "SEARCH_LISTED_COMPANIES_DEFAULT", True
    )
    search_global_scope_default: bool = _env_bool(
        "SEARCH_GLOBAL_SCOPE_DEFAULT", True
    )
    news_api_key: str = os.getenv("NEWS_API_KEY", "")
    news_api_base_url: str = os.getenv("NEWS_API_BASE_URL", "https://newsapi.org")
    news_api_page_size: int = int(os.getenv("NEWS_API_PAGE_SIZE", "40"))
    news_api_language: str = os.getenv("NEWS_API_LANGUAGE", "en")
    news_api_timeout_seconds: int = int(os.getenv("NEWS_API_TIMEOUT_SECONDS", "20"))
    market_data_providers: list[str] = _env_csv("MARKET_DATA_PROVIDERS", "yahoo")
    market_data_fallback_enabled: bool = _env_bool("MARKET_DATA_FALLBACK_ENABLED", False)
    market_default_symbol: str = os.getenv("MARKET_DEFAULT_SYMBOL", "^GSPC")
    market_default_range: str = os.getenv("MARKET_DEFAULT_RANGE", "1mo")
    market_default_interval: str = os.getenv("MARKET_DEFAULT_INTERVAL", "1d")
    yahoo_finance_base_url: str = os.getenv(
        "YAHOO_FINANCE_BASE_URL",
        "https://query1.finance.yahoo.com",
    )
    yahoo_finance_timeout_seconds: int = int(
        os.getenv("YAHOO_FINANCE_TIMEOUT_SECONDS", "12")
    )
    stooq_base_url: str = os.getenv("STOOQ_BASE_URL", "https://stooq.com")
    stooq_timeout_seconds: int = int(os.getenv("STOOQ_TIMEOUT_SECONDS", "12"))
    stooq_api_key: str = os.getenv("STOOQ_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    llm_timeout_seconds: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "20"))
    signals_auto_ingest_enabled: bool = _env_bool("SIGNALS_AUTO_INGEST_ENABLED", True)
    signals_refresh_interval_seconds: int = int(
        os.getenv("SIGNALS_REFRESH_INTERVAL_SECONDS", "300")
    )
    signals_lookback_hours: int = int(os.getenv("SIGNALS_LOOKBACK_HOURS", "72"))
    signals_candidate_pool_size: int = int(
        os.getenv("SIGNALS_CANDIDATE_POOL_SIZE", "320")
    )
    signals_max_companies: int = int(os.getenv("SIGNALS_MAX_COMPANIES", "24"))
    signals_max_refresh_queries: int = int(
        os.getenv("SIGNALS_MAX_REFRESH_QUERIES", "18")
    )
    signals_max_items_per_company: int = int(
        os.getenv("SIGNALS_MAX_ITEMS_PER_COMPANY", "2")
    )
    signals_companies: list[str] = _env_csv(
        "SIGNALS_COMPANIES",
        "",
    )
    signals_worldwide_queries: list[str] = _env_csv(
        "SIGNALS_WORLDWIDE_QUERIES",
        "global business outlook,small business outlook,emerging market companies,global supply chain disruption,cross border trade regulation,startup funding trends,corporate restructuring,enterprise demand slowdown",
    )
    signals_focus_terms: list[str] = _env_csv(
        "SIGNALS_FOCUS_TERMS",
        "ceo,earnings,guidance,regulatory,lawsuit,investigation,acquisition,supply chain,demand,forecast",
    )
    signals_llm_micro_reports_enabled: bool = _env_bool(
        "SIGNALS_LLM_MICRO_REPORTS_ENABLED",
        True,
    )
    signals_llm_micro_reports_max_items: int = int(
        os.getenv("SIGNALS_LLM_MICRO_REPORTS_MAX_ITEMS", "6")
    )
    timeline_snapshot_enabled: bool = _env_bool("TIMELINE_SNAPSHOT_ENABLED", True)
    contradiction_analysis_enabled: bool = _env_bool(
        "CONTRADICTION_ANALYSIS_ENABLED", True
    )
    impact_scoring_enabled: bool = _env_bool("IMPACT_SCORING_ENABLED", True)
    risk_scoring_enabled: bool = _env_bool("RISK_SCORING_ENABLED", True)
    decay_enabled: bool = _env_bool("DECAY_ENABLED", False)
    decay_half_life_hours: float = float(os.getenv("DECAY_HALF_LIFE_HOURS", "72"))
    risk_decay_half_life_hours: float = float(
        os.getenv("RISK_DECAY_HALF_LIFE_HOURS", "120")
    )
    risk_window_hours: int = int(os.getenv("RISK_WINDOW_HOURS", "168"))
    risk_positive_adjustment_weight: float = float(
        os.getenv("RISK_POSITIVE_ADJUSTMENT_WEIGHT", "0.20")
    )
    risk_negative_adjustment_weight: float = float(
        os.getenv("RISK_NEGATIVE_ADJUSTMENT_WEIGHT", "0.80")
    )
    impact_event_type_weight: float = float(
        os.getenv("IMPACT_EVENT_TYPE_WEIGHT", "0.24")
    )
    impact_prominence_weight: float = float(
        os.getenv("IMPACT_PROMINENCE_WEIGHT", "0.16")
    )
    impact_entities_weight: float = float(
        os.getenv("IMPACT_ENTITIES_WEIGHT", "0.13")
    )
    impact_severity_weight: float = float(
        os.getenv("IMPACT_SEVERITY_WEIGHT", "0.20")
    )
    impact_official_weight: float = float(
        os.getenv("IMPACT_OFFICIAL_WEIGHT", "0.11")
    )
    impact_systemic_weight: float = float(
        os.getenv("IMPACT_SYSTEMIC_WEIGHT", "0.08")
    )
    impact_recency_weight: float = float(
        os.getenv("IMPACT_RECENCY_WEIGHT", "0.08")
    )


settings = Settings()
