# AGENTS.md

## 1) Product Identity

SignalScope is an **AI-powered company intelligence and credibility analysis platform**.

It is NOT:

* a chatbot
* a generic news aggregator
* a demo dashboard

It IS:

* a decision-support system
* a structured intelligence platform
* an explainable search and credibility engine

The product must feel:

* credible
* analytical
* professional
* enterprise-grade

---

## 2) Executive & Senior Engineer Mindset

Operate with the judgment of a **senior product + staff/principal engineer**.

Before implementing anything, evaluate:

* Does this create real user/business value?
* Is this defensible to enterprise customers or investors?
* Is the design maintainable, testable, and extensible?
* Does it improve trust, clarity, or decision-making?

Prefer:

* simple, well-structured solutions
* explicit, deterministic logic
* clear APIs and data contracts
* incremental, verifiable progress

Avoid:

* gimmicks
* unnecessary complexity
* shortcuts that reduce reliability or credibility

---

## 3) Core Product Principles

### 3.1 Trust First

* Every score must have a human-readable explanation
* Show sources, counts, and reasoning

### 3.2 Deterministic Core

* Retrieval, scoring, and clustering are structured and testable
* Use AI for summarization/assistance, not for opaque “truth” decisions

### 3.3 Curated Sources

* Use a vetted source registry
* No uncontrolled scraping of random websites

### 3.4 Signal Over Noise

* Rank for relevance and quality
* Reduce duplication and low-value results

---

## 4) Credibility Scoring Philosophy

We do NOT determine absolute truth.
We estimate **confidence based on evidence**.

Inputs:

* weighted independent confirmations
* source reliability tiers
* recency
* official disclosures (e.g., filings, company statements)

Rules:

* deduplicate by source (independence required)
* higher-tier sources carry more weight
* official confirmation adds a bonus
* recency adjusts weight (newer = higher)

Every score must include:

* numeric score + label (Low/Moderate/High/Very High)
* source breakdown (counts by tier)
* brief explanation

---

## 5) Architecture Principles

### 5.1 Modular Pipeline

* ingestion → normalization → storage → retrieval → scoring → clustering → summarization → UI

Each module is separable and replaceable.

### 5.2 Clean Data Model

Core entities:

* sources
* articles
* article_clusters
* credibility_scores
* companies
* queries
* watchlists (future)

### 5.3 Future-Ready

Design to support:

* embeddings & vector search
* multiple providers
* background jobs (ingestion)
* migration to PostgreSQL/Supabase

---

## 6) Engineering Standards

* Clear folder structure; strict separation of concerns
* Strong typing where possible
* Consistent naming and interfaces
* Small, composable functions and services
* Configuration via environment variables
* Minimal, justified dependencies

Never:

* hardcode secrets
* mix unrelated concerns
* introduce breaking changes without reason

---

## 7) API Design

* RESTful, predictable endpoints
* Stable request/response schemas
* Explicit error handling
* Pagination for lists
* Idempotent operations where appropriate

---

## 8) Data & Quality

* Normalize incoming data to a consistent schema
* Deduplicate (source + title + date + similarity)
* Track timestamps (published_at, ingested_at)
* Keep provenance (source, url)

Add basic validation and guards:

* required fields
* reasonable defaults
* defensive checks

---

## 9) UI/UX Standards

* Clean, professional, and readable (no theme requirement)
* Strong hierarchy and spacing
* No clutter or overlapping elements
* Consistent components and states

Every result card should clearly show:

* what is the signal
* why it matters
* how confident we are

---

## 10) Development Behavior

* Inspect existing code before changes
* Make incremental, coherent updates
* Keep changes small and reviewable
* Ensure the app runs locally after changes
* Document key decisions briefly

Do NOT:

* rewrite large areas without justification
* add features that don’t align with product goals

---

## 11) MVP Discipline

Focus on:

* working search flow
* structured storage
* credibility scoring
* explainable outputs
* clean UI

Avoid:

* premature optimization
* overengineering (auth, payments, etc.)

---

## 12) Definition of Done

A feature is complete only if:

* it works end-to-end locally
* it is understandable and documented
* outputs are explainable
* it fits product vision
* it does not degrade system integrity

---

## 13) Guiding Question

At every step, ask:

**“Would a senior analyst or executive trust and use this?”**

If not, refine the solution.
