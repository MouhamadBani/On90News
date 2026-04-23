# One90News MVP

One90News is an AI-powered company intelligence and credibility analysis platform designed as a decision-support system.
This scaffold delivers a clean MVP foundation with deterministic retrieval, event clustering, and explainable credibility scoring.

## Stack

- Frontend: Next.js (App Router), TypeScript, Tailwind CSS
- Backend: FastAPI (Python), REST API
- Database: SQLite (local) and Supabase Postgres (production) with SQLModel ORM

## Architecture

### Backend (`/backend`)

- `app/main.py`: FastAPI app setup, CORS, route registration, startup initialization
- `app/api/`: route handlers (`/health`, `/search`, `/sources`, `/articles`, `/articles/{id}`)
- `app/models/`: SQLModel entities and relationships
- `app/providers/`: pluggable provider interface and implementations
- `app/services/ingestion_service.py`: provider orchestration, normalization persistence, dedupe
- `app/services/clustering/`: modular clustering layer (similarity + assignment)
- `app/services/query/`: query understanding and intent parsing
- `app/services/retrieval/`: keyword, semantic, hybrid retrieval and ranking
- `app/services/summarization/`: evidence builder + deterministic analyst briefing service
- `app/services/search_service.py`: orchestration of ingestion + query parsing + hybrid retrieval
- `app/core/`: config, normalization utilities, credibility scoring engine
- `app/db/`: engine/session, schema initialization, idempotent seed data

### Frontend (`/frontend`)

- `app/page.tsx`: search entry page
- `app/results/page.tsx`: results view route
- `components/`: search form, results container, result cards, empty state
- `lib/api.ts`: backend API client
- `lib/types.ts`: typed contracts for API responses

## Data Model

Core entities implemented:

- `sources`
- `articles`
- `article_clusters`
- `credibility_scores`
- `companies`
- `queries`

Each includes timestamps and normalized fields where relevant.
Relationships are defined between articles, sources, companies, clusters, and credibility scores.

## Ingestion + Retrieval Pipeline

`/search` triggers a structured ingest-then-retrieve flow:

1. Provider registry resolves enabled providers (default: `mock`, optional `newsapi`)
2. Providers fetch source-native payloads
3. Payloads are normalized into a unified article schema
4. Ingestion service deduplicates and persists normalized articles
5. Clustering service compares each new article to existing event clusters
6. Article is assigned to best matching cluster or a new cluster is created
7. Query parser extracts company/topic/date/sentiment/request intent from natural language
8. Hybrid retriever combines keyword + semantic retrieval and ranks results with explainable signals
9. Search response returns article results and cluster results with ranking reasons

Provider behavior:

- `newsapi`: live external API source
- `mock`: deterministic local fallback/testing source
- graceful fallback to `mock` if a live provider fails and mock is not already configured

Deduplication uses:

- `source + normalized_title + published_at`
- URL guard
- near-duplicate similarity check (same source + time window)

Clustering uses a weighted lexical/hybrid score:

- normalized title similarity
- normalized text cosine similarity (token-frequency vector)
- keyword overlap (Jaccard)

Hybrid retrieval uses:

- keyword matching over title, normalized text, company, source, cluster topic
- semantic matching via lightweight cosine similarity on token vectors
- explainable ranking with weighted relevance + credibility + recency + official support

## Credibility Scoring (Deterministic)

Formula:

`score = weighted_confirmations + official_bonus`

Rules:

- Tier 1 weight: `1.0`
- Tier 2 weight: `0.7`
- Tier 3 weight: `0.3`
- Source deduplication enforced (independent confirmations only)
- Recency multiplier applied to each confirmation
- Official disclosure bonus: `+2.0` if official source present (e.g., SEC)

Scoring now supports:

- article-level credibility view
- cluster/event-level credibility view

Each result includes:

- score and label (`Low`, `Moderate`, `High`, `Very High`)
- tier breakdown
- independent source count
- explanation

## Seed Data

Trusted sources are seeded automatically on startup:

- Reuters
- Bloomberg
- Financial Times
- WSJ
- CNBC
- Forbes
- SEC

Seeded companies, clusters, and articles are included to make search functional immediately.

## API Endpoints

- `GET /health`
- `POST /search`
- `POST /brief`
- `POST /brief/cluster/{id}`
- `GET /market/curve`
- `GET /sources`
- `GET /articles`
- `GET /articles/{id}`

## Data Flow

User Query -> Provider Fetch -> Normalization -> Deduplication -> Clustering -> Query Parsing -> Keyword + Semantic Retrieval -> Hybrid Ranking -> Evidence Selection -> Grounded Brief Summary -> Structured Response -> Frontend Analyst Panels + Result Cards

## Local Setup

## Prerequisites

- Python 3.11+
- Node.js 18+
- npm

## Run Backend (FastAPI)

```powershell
cd C:\Projects\NLPNews\backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:INGESTION_PROVIDERS="newsapi,mock"
$env:INGESTION_FALLBACK_TO_MOCK="true"
$env:NEWS_API_KEY="YOUR_NEWSAPI_KEY"
$env:NEWS_API_LANGUAGE="en"
$env:MARKET_DATA_PROVIDERS="yahoo"
$env:MARKET_DATA_FALLBACK_ENABLED="false"
# Optional Stooq backup (if you have a Stooq API key):
# $env:MARKET_DATA_PROVIDERS="yahoo,stooq"
# $env:STOOQ_API_KEY="YOUR_STOOQ_API_KEY"
$env:CLUSTERING_ASSIGNMENT_THRESHOLD="0.45"
$env:CLUSTERING_TITLE_WEIGHT="0.45"
$env:CLUSTERING_TEXT_WEIGHT="0.35"
$env:CLUSTERING_KEYWORD_WEIGHT="0.20"
$env:KEYWORD_WEIGHT="0.32"
$env:SEMANTIC_WEIGHT="0.28"
$env:CREDIBILITY_WEIGHT="0.22"
$env:RECENCY_WEIGHT="0.13"
$env:OFFICIAL_WEIGHT="0.05"
py -3.11 -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

You can use [backend/.env.example](C:/Projects/NLPNews/backend/.env.example) as a reference for local environment variables.

Backend URL: `http://127.0.0.1:8000`
OpenAPI docs: `http://127.0.0.1:8000/docs`

## Run Frontend (Next.js)

```powershell
cd C:\Projects\NLPNews\frontend
npm install
$env:NEXT_PUBLIC_API_BASE_URL="http://127.0.0.1:8000"
npm run dev
```

Frontend URL: `http://localhost:3000`

## Test Hybrid Search Locally

1. Start backend.
2. Trigger a search call:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/search" -ContentType "application/json" -Body '{"query":"latest credible bad news about Tesla","limit":20}'
```

3. Observe backend logs for:

- `event=ingestion_started`
- `event=provider_fetch_completed`
- `event=newsapi_request_started`
- `event=newsapi_request_completed`
- `event=provider_fetch_error` (when API errors)
- `event=provider_fallback_to_mock` (when fallback engaged)
- `event=ingestion_finished`
- `event=clustering_started`
- `event=cluster_article_compared`
- `event=cluster_assigned` or `event=cluster_created`
- `event=cluster_source_independence`
- `event=search_ingestion_summary`
- `event=query_parsed`
- `event=keyword_matches_found`
- `event=semantic_matches_found`
- `event=ranking_decision`
- `event=hybrid_ranking_completed`
- `event=briefing_generation_started`
- `event=evidence_items_selected`
- `event=briefing_summary_generated`
- `event=weak_evidence_detected` (when evidence is weak)
- `event=conflicting_evidence_detected` (when evidence conflicts)

4. Verify response includes ranking + cluster results:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/search" -ContentType "application/json" -Body '{"query":"official reports on Nvidia export controls","limit":20}'
```

5. Generate grounded analyst briefing output:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/brief" -ContentType "application/json" -Body '{"query":"latest credible bad news about Tesla","limit":20,"evidence_limit":8}'
```

6. Generate cluster-specific briefing output:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/brief/cluster/1" -ContentType "application/json" -Body '{"evidence_limit":6}'
```

7. Validate real market curve data:

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/market/curve?symbol=AAPL&range=3mo&interval=1d"
```

## Real Provider Notes

- No API keys are hardcoded. Configure `NEWS_API_KEY` via environment variables (or `backend/.env.example` values in your local environment setup).
- Market curve defaults to Yahoo Finance real data. Stooq is optional and requires `STOOQ_API_KEY`.
- To run mock-only mode:

```powershell
$env:INGESTION_PROVIDERS="mock"
```

- To run NewsAPI-only mode with mock fallback on provider failure:

```powershell
$env:INGESTION_PROVIDERS="newsapi"
$env:INGESTION_FALLBACK_TO_MOCK="true"
```

## Production Deployment (Supabase + Vercel + Render/Railway)

### 1) Create Supabase Postgres

1. Create a Supabase project.
2. Copy the Postgres connection string from Supabase.
3. Keep SSL enabled (`sslmode=require`).

Example:

```text
postgresql://postgres:<password>@<host>:5432/postgres?sslmode=require
```

The backend auto-normalizes `postgres://` and `postgresql://` URLs to a SQLAlchemy-compatible psycopg URL.

### 2) Deploy Backend (Render)

This repo includes [render.yaml](C:/Projects/NLPNews/render.yaml) and [backend/Procfile](C:/Projects/NLPNews/backend/Procfile).

Set these required environment variables in Render:

- `APP_ENV=production`
- `DATABASE_URL=<your_supabase_connection_string>`
- `SEED_ON_STARTUP=false`
- `CORS_ORIGINS=https://<your-vercel-domain>`
- `CORS_ORIGIN_REGEX=^https://([a-zA-Z0-9-]+\.)*vercel\.app$`
- `INGESTION_PROVIDERS=newsapi,mock`
- `INGESTION_FALLBACK_TO_MOCK=true`
- `NEWS_API_KEY=<your_news_api_key>`

Start command:

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

### 3) Deploy Backend (Railway alternative)

This repo includes [backend/railway.toml](C:/Projects/NLPNews/backend/railway.toml) and [backend/Dockerfile](C:/Projects/NLPNews/backend/Dockerfile).

Use the same environment variables listed for Render.

### 4) Deploy Frontend (Vercel)

1. Import the repo into Vercel.
2. Set project root directory to `frontend`.
3. Add environment variable:
   - `NEXT_PUBLIC_API_BASE_URL=https://<your-backend-domain>`
4. Deploy.

Optional local template:

- [frontend/.env.example](C:/Projects/NLPNews/frontend/.env.example)

### 5) Go-Live Verification

After deployment, validate:

1. Backend health:
   - `GET https://<backend-domain>/health`
2. Search API:
   - `POST https://<backend-domain>/search`
3. Briefing API:
   - `POST https://<backend-domain>/brief`
4. Frontend browser flow:
   - Search from home page
   - Open result source links
   - Confirm analyst briefing + evidence cards render

### 6) Production Notes

- Keep `SEED_ON_STARTUP=false` in production.
- Keep Supabase credentials and NewsAPI keys only in host environment variables.
- If you add a custom frontend domain, append it to `CORS_ORIGINS`.
