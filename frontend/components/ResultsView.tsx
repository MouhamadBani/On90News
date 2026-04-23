"use client";

import { AnimatePresence, motion } from "framer-motion";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import AlertsPanel from "@/components/AlertsPanel";
import BriefingPanel from "@/components/BriefingPanel";
import BrandLogo from "@/components/branding/BrandLogo";
import ClusterResultCard from "@/components/ClusterResultCard";
import ClusterTimelinePanel from "@/components/ClusterTimelinePanel";
import CompanyRiskPanel from "@/components/CompanyRiskPanel";
import EmptyState from "@/components/EmptyState";
import MarketCurvePanel, { type MarketCurveRange } from "@/components/MarketCurvePanel";
import QueryResearchPanel from "@/components/QueryResearchPanel";
import ResultCard from "@/components/ResultCard";
import SearchForm from "@/components/SearchForm";
import StockNewsPanel from "@/components/StockNewsPanel";
import {
  fetchClusterTimeline,
  fetchCompanies,
  fetchMarketCurve,
  generateBrief,
  searchArticles
} from "@/lib/api";
import { APP_COPY, type AppLang } from "@/lib/i18n";
import { fadeInUp, staggerChildren } from "@/lib/motion";
import type {
  BriefingResponse,
  ClusterTimelineResponse,
  Company,
  MarketCurveResponse,
  SearchResponse
} from "@/lib/types";

type ResultsViewProps = {
  query: string;
  company: string;
  lang: AppLang;
};

function resultsCountLabel(total: number, lang: AppLang): string {
  if (lang === "fr") {
    return `${total} résultat${total > 1 ? "s" : ""}`;
  }
  return `${total} result${total === 1 ? "" : "s"}`;
}

type MarketResolution = {
  symbol: string;
  company: string;
};

function isLikelyTicker(value: string): boolean {
  if (!value) {
    return false;
  }
  const upper = value.toUpperCase();
  return upper === value && value.length <= 8 && /^[A-Z.\-^]+$/.test(value);
}

function resolveMarketFromResults(
  response: SearchResponse | null,
  companyFilter: string
): MarketResolution | null {
  const rawCompanyValue = companyFilter.trim();
  if (!rawCompanyValue || !response || response.results.length === 0) {
    return null;
  }

  const companyValue = rawCompanyValue.toUpperCase();
  if (isLikelyTicker(rawCompanyValue)) {
    return {
      symbol: companyValue,
      company: companyValue
    };
  }

  const normalizedFilter = rawCompanyValue.toLowerCase();
  let bestScore = -1;
  let bestMatch: SearchResponse["results"][number] | null = null;

  for (const item of response.results) {
    const companyName = item.company.name.toLowerCase();
    const ticker = item.company.ticker?.toLowerCase() ?? "";
    let score = 0;

    if (ticker && ticker === normalizedFilter) {
      score = 120;
    } else if (companyName === normalizedFilter) {
      score = 110;
    } else if (companyName.startsWith(normalizedFilter)) {
      score = 100;
    } else if (ticker && ticker.startsWith(normalizedFilter)) {
      score = 95;
    } else if (companyName.includes(normalizedFilter)) {
      score = 90;
    } else if (ticker && ticker.includes(normalizedFilter)) {
      score = 85;
    }

    if (score > bestScore) {
      bestScore = score;
      bestMatch = item;
    }
  }

  if (bestMatch?.company.ticker && bestScore > 0) {
    return {
      symbol: bestMatch.company.ticker.toUpperCase(),
      company: bestMatch.company.name
    };
  }

  return null;
}

function scoreCompanyCandidate(candidate: Company, companyFilter: string): number {
  const normalizedFilter = companyFilter.trim().toLowerCase();
  if (!normalizedFilter) {
    return 0;
  }

  const ticker = candidate.ticker?.toLowerCase() ?? "";
  const name = candidate.name.toLowerCase();

  if (ticker && ticker === normalizedFilter) {
    return 120;
  }
  if (name === normalizedFilter) {
    return 110;
  }
  if (name.startsWith(normalizedFilter)) {
    return 100;
  }
  if (ticker && ticker.startsWith(normalizedFilter)) {
    return 95;
  }
  if (name.includes(normalizedFilter)) {
    return 90;
  }
  if (ticker && ticker.includes(normalizedFilter)) {
    return 85;
  }

  return 0;
}

function selectBestCompanyMatch(candidates: Company[], companyFilter: string): Company | null {
  let bestScore = -1;
  let bestCandidate: Company | null = null;

  for (const candidate of candidates) {
    const score = scoreCompanyCandidate(candidate, companyFilter);
    if (score > bestScore) {
      bestScore = score;
      bestCandidate = candidate;
    }
  }

  if (!bestCandidate || !bestCandidate.ticker || bestScore <= 0) {
    return null;
  }
  return bestCandidate;
}

function resolveInterval(range: MarketCurveRange): "5m" | "1d" | "1wk" | "1mo" {
  if (range === "1d") {
    return "5m";
  }
  if (range === "max") {
    return "1mo";
  }
  if (range === "1y") {
    return "1wk";
  }
  return "1d";
}

export default function ResultsView({ query, company, lang }: ResultsViewProps) {
  const [data, setData] = useState<SearchResponse | null>(null);
  const [briefing, setBriefing] = useState<BriefingResponse | null>(null);
  const [marketCurve, setMarketCurve] = useState<MarketCurveResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [briefingError, setBriefingError] = useState<string | null>(null);
  const [marketCurveError, setMarketCurveError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [briefingLoading, setBriefingLoading] = useState<boolean>(false);
  const [marketCurveLoading, setMarketCurveLoading] = useState<boolean>(false);
  const [clusterTimeline, setClusterTimeline] = useState<ClusterTimelineResponse | null>(null);
  const [clusterTimelineLoading, setClusterTimelineLoading] = useState<boolean>(false);
  const [viewMode, setViewMode] = useState<"articles" | "clusters">("articles");
  const [marketRange, setMarketRange] = useState<MarketCurveRange>("3mo");
  const [marketSymbol, setMarketSymbol] = useState<string | null>(null);
  const [focusedCompany, setFocusedCompany] = useState<string | null>(null);

  const copy = APP_COPY[lang];
  const cleanedQuery = useMemo(() => query.trim(), [query]);
  const cleanedCompany = useMemo(() => company.trim(), [company]);
  const hasCompanyFilter = cleanedCompany.length > 0;

  useEffect(() => {
    if (!cleanedQuery) {
      setData(null);
      setBriefing(null);
      setMarketCurve(null);
        setMarketRange("3mo");
        setMarketSymbol(null);
        setFocusedCompany(null);
        setClusterTimeline(null);
        setError(null);
        setBriefingError(null);
        setMarketCurveError(null);
      setLoading(false);
      setBriefingLoading(false);
      setMarketCurveLoading(false);
      return;
    }

    let active = true;

    const load = async () => {
      let searchSucceeded = false;
      setLoading(true);
      setBriefingLoading(true);
      setError(null);
      setBriefingError(null);

      try {
        const searchResponse = await searchArticles({
          query: cleanedQuery,
          company: cleanedCompany || undefined,
          limit: 20,
          lang
        });

        if (active) {
          setData(searchResponse);
          searchSucceeded = true;
        }
      } catch (loadError) {
        if (active) {
          const message =
            loadError instanceof Error
              ? loadError.message
              : "Unable to load search results from the backend API.";
          setError(message);
          setData(null);
          setBriefing(null);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }

      if (searchSucceeded) {
        try {
          const briefingResponse = await generateBrief({
            query: cleanedQuery,
            company: cleanedCompany || undefined,
            limit: 20,
            evidence_limit: 8,
            ingest_fresh_data: false,
            lang
          });

          if (active) {
            setBriefing(briefingResponse);
          }
        } catch (loadError) {
          if (active) {
            const message =
              loadError instanceof Error ? loadError.message : "Unable to load analyst briefing.";
            setBriefingError(message);
            setBriefing(null);
          }
        } finally {
          if (active) {
            setBriefingLoading(false);
          }
        }
      } else if (active) {
        setBriefingLoading(false);
      }
    };

    void load();

    return () => {
      active = false;
    };
  }, [cleanedCompany, cleanedQuery, lang]);

  useEffect(() => {
    if (!data) {
      return;
    }
    if (viewMode === "clusters" && (!data.cluster_results || data.cluster_results.length === 0)) {
      setViewMode("articles");
    }
  }, [data, viewMode]);

  useEffect(() => {
    if (!data) {
      setClusterTimeline(null);
      setClusterTimelineLoading(false);
      return;
    }

    const candidateClusterId =
      data.cluster_results?.[0]?.cluster.id ??
      data.results.find((item) => item.cluster?.id)?.cluster?.id ??
      null;
    if (!candidateClusterId) {
      setClusterTimeline(null);
      setClusterTimelineLoading(false);
      return;
    }

    let active = true;
    const loadTimeline = async () => {
      setClusterTimelineLoading(true);
      try {
        const response = await fetchClusterTimeline(candidateClusterId, { limit: 16 });
        if (active) {
          setClusterTimeline(response);
        }
      } catch {
        if (active) {
          setClusterTimeline(null);
        }
      } finally {
        if (active) {
          setClusterTimelineLoading(false);
        }
      }
    };

    void loadTimeline();
    return () => {
      active = false;
    };
  }, [data]);

  useEffect(() => {
    let active = true;

    const resolve = async () => {
      if (!hasCompanyFilter) {
        if (active) {
          setMarketSymbol(null);
          setFocusedCompany(null);
        }
        return;
      }

      if (isLikelyTicker(cleanedCompany)) {
        if (active) {
          const ticker = cleanedCompany.toUpperCase();
          setMarketSymbol(ticker);
          setFocusedCompany(ticker);
        }
        return;
      }

      const fromResults = resolveMarketFromResults(data, cleanedCompany);
      if (fromResults) {
        if (active) {
          setMarketSymbol(fromResults.symbol);
          setFocusedCompany(fromResults.company);
        }
        return;
      }

      try {
        const companiesResponse = await fetchCompanies({
          search: cleanedCompany,
          listedOnly: true,
          limit: 25,
          offset: 0
        });

        if (!active) {
          return;
        }

        const bestMatch = selectBestCompanyMatch(companiesResponse.results, cleanedCompany);
        if (bestMatch?.ticker) {
          setMarketSymbol(bestMatch.ticker.toUpperCase());
          setFocusedCompany(bestMatch.name);
        } else {
          setMarketSymbol(null);
          setFocusedCompany(null);
        }
      } catch {
        if (active) {
          setMarketSymbol(null);
          setFocusedCompany(null);
        }
      }
    };

    void resolve();
    return () => {
      active = false;
    };
  }, [cleanedCompany, data, hasCompanyFilter]);

  useEffect(() => {
    if (!cleanedQuery || !hasCompanyFilter || !marketSymbol) {
      setMarketCurve(null);
      setMarketCurveError(null);
      setMarketCurveLoading(false);
      return;
    }

    let active = true;
    const loadMarketCurve = async () => {
      setMarketCurveLoading(true);
      setMarketCurveError(null);
      try {
        const curveResponse = await fetchMarketCurve({
          symbol: marketSymbol,
          range: marketRange,
          interval: resolveInterval(marketRange)
        });
        if (active) {
          setMarketCurve(curveResponse);
        }
      } catch (curveError) {
        if (active) {
          const message = curveError instanceof Error ? curveError.message : "Unable to load market curve.";
          setMarketCurveError(message);
          setMarketCurve(null);
        }
      } finally {
        if (active) {
          setMarketCurveLoading(false);
        }
      }
    };

    void loadMarketCurve();
    return () => {
      active = false;
    };
  }, [cleanedQuery, hasCompanyFilter, marketRange, marketSymbol]);

  return (
    <main className="mx-auto w-full px-4 pb-14 pt-4 sm:px-6 sm:pb-16 sm:pt-6 lg:px-12 lg:pb-20 xl:px-16">
      <motion.header
        className="mb-8 text-center"
        variants={fadeInUp(0)}
        initial="hidden"
        animate="show"
      >
        <div className="flex justify-center">
          <BrandLogo compact className="mb-2 scale-[1.1] sm:scale-[1.25]" />
        </div>
        <p className="text-xs font-medium uppercase tracking-[0.2em] text-slate-500">{copy.searchResults}</p>
        <h1 className="mt-2 font-display text-4xl font-semibold tracking-tight text-slate-900 sm:text-5xl lg:text-6xl">
          {copy.intelligenceResults}
        </h1>
        <p className="mx-auto mt-3 max-w-4xl text-base text-slate-600 sm:text-lg">
          {copy.searchLabel}: <span className="font-medium text-slate-900">{cleanedQuery || "N/A"}</span>
          {cleanedCompany ? (
            <>
              {" "}
              | {copy.filterLabel}: <span className="font-medium text-slate-900">{cleanedCompany}</span>
            </>
          ) : null}
        </p>

        <Link
          className="mt-5 inline-flex h-11 items-center gap-2 rounded-full bg-white px-5 text-sm font-semibold text-slate-800 shadow-[0_10px_30px_-24px_rgba(20,10,60,0.55)] transition-colors hover:text-slate-900"
          href={`/?lang=${lang}`}
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" aria-hidden="true">
            <path
              d="M15 18L9 12L15 6"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          {copy.newSearch}
        </Link>
      </motion.header>

      <section className="mb-8">
        <SearchForm
          initialQuery={cleanedQuery}
          initialCompany={cleanedCompany}
          variant="inline"
          submitLabel={copy.update}
          lang={lang}
        />
      </section>

      {!loading && !error && data?.query_understanding ? (
        <QueryResearchPanel queryUnderstanding={data.query_understanding} lang={lang} />
      ) : null}

      {!cleanedQuery && <EmptyState title={copy.noResultsTitle} message={copy.noResultsMessageStart} />}

      <AnimatePresence>
        {loading ? (
          <motion.section
            key="loading"
            className="mx-auto max-w-6xl space-y-4"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            {[0, 1, 2].map((item) => (
              <div
                key={item}
                className="rounded-[1.75rem] bg-white/70 p-6 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)]"
              >
                <div className="skeleton-strip h-5 w-2/3" />
                <div className="skeleton-strip mt-3 h-4 w-1/3" />
                <div className="skeleton-strip mt-5 h-4 w-full" />
              </div>
            ))}
          </motion.section>
        ) : null}
      </AnimatePresence>

      {error && (
        <motion.div
          className="mx-auto max-w-6xl rounded-[1.75rem] bg-red-500/10 p-6 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)]"
          variants={fadeInUp(0)}
          initial="hidden"
          animate="show"
        >
          <p className="text-sm font-semibold text-slate-900">{copy.searchFailed}</p>
          <p className="mt-1 text-sm text-slate-700">{error}</p>
        </motion.div>
      )}

      {hasCompanyFilter ? (
        <section className="mx-auto mb-6 w-full max-w-6xl">
          <MarketCurvePanel
            curve={marketCurve}
            loading={marketCurveLoading}
            error={marketCurveError}
            lang={lang}
            focusedSymbol={marketSymbol}
            focusedCompany={focusedCompany}
            selectedRange={marketRange}
            onSelectRange={setMarketRange}
          />
        </section>
      ) : null}

      {!loading && !error && data?.results && data.results.length > 0 ? (
        <section className="mx-auto mb-6 w-full max-w-6xl">
          <StockNewsPanel items={data.results.slice(0, 4)} lang={lang} />
        </section>
      ) : null}

      {!error && briefingLoading && (
        <section className="mx-auto max-w-6xl rounded-[1.75rem] bg-white/70 p-6 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)]">
          <div className="skeleton-strip h-5 w-1/3" />
          <div className="skeleton-strip mt-3 h-8 w-2/3" />
          <div className="skeleton-strip mt-4 h-4 w-full" />
          <div className="skeleton-strip mt-2 h-4 w-5/6" />
        </section>
      )}

      {!error && briefingError && (
        <motion.div
          className="mx-auto max-w-6xl rounded-[1.75rem] bg-amber-500/10 p-6 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)]"
          variants={fadeInUp(0)}
          initial="hidden"
          animate="show"
        >
          <p className="text-sm font-semibold text-slate-900">{copy.briefingUnavailable}</p>
          <p className="mt-1 text-sm text-slate-700">{briefingError}</p>
        </motion.div>
      )}

      {!error && !briefingLoading && briefing && <BriefingPanel briefing={briefing} lang={lang} />}

      {!loading && !error && data?.company_risk ? (
        <CompanyRiskPanel risks={data.company_risk} lang={lang} />
      ) : null}

      {!loading && !error && data?.generated_alerts ? (
        <AlertsPanel alerts={data.generated_alerts} lang={lang} />
      ) : null}

      {!loading && !error && !clusterTimelineLoading && clusterTimeline ? (
        <ClusterTimelinePanel
          clusterTopic={clusterTimeline.topic ?? null}
          timeline={clusterTimeline.timeline}
          lang={lang}
        />
      ) : null}

      {!loading && !error && data && data.results.length === 0 && (
        <EmptyState title={copy.noResultsTitle} message={copy.noResultsMessageQuery} />
      )}

      {!loading && !error && data && data.results.length > 0 && (
        <section className="mx-auto w-full max-w-6xl">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="text-sm text-slate-600">{resultsCountLabel(data.total_results, lang)}</div>
            <div className="inline-flex rounded-full bg-white p-1">
              <button
                type="button"
                onClick={() => setViewMode("articles")}
                className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${
                  viewMode === "articles" ? "bg-slate-900 text-white" : "text-slate-700"
                }`}
              >
                {copy.viewModeArticles}
              </button>
              <button
                type="button"
                onClick={() => setViewMode("clusters")}
                className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${
                  viewMode === "clusters" ? "bg-slate-900 text-white" : "text-slate-700"
                }`}
              >
                {copy.viewModeClusters}
              </button>
            </div>
          </div>

          {viewMode === "articles" ? (
            <motion.div className="space-y-4" variants={staggerChildren(0.06)} initial="hidden" animate="show">
              {data.results.map((result) => (
                <motion.div key={result.id} variants={fadeInUp(0)}>
                  <ResultCard result={result} lang={lang} />
                </motion.div>
              ))}
            </motion.div>
          ) : data.cluster_results && data.cluster_results.length > 0 ? (
            <motion.div className="space-y-4" variants={staggerChildren(0.06)} initial="hidden" animate="show">
              {data.cluster_results.map((result) => (
                <motion.div key={result.cluster.id} variants={fadeInUp(0)}>
                  <ClusterResultCard result={result} lang={lang} />
                </motion.div>
              ))}
            </motion.div>
          ) : (
            <EmptyState title={copy.noClustersTitle} message={copy.noClustersMessage} />
          )}
        </section>
      )}
    </main>
  );
}
