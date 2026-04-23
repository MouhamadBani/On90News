"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useCallback, useEffect, useMemo, useState } from "react";

import { fetchSignals } from "@/lib/api";
import { resolveArticleUrl } from "@/lib/articleUrl";
import { APP_COPY, localizeConfidenceLabel, type AppLang } from "@/lib/i18n";
import { fadeInUp, staggerChildren } from "@/lib/motion";
import type { LiveSignalsResponse } from "@/lib/types";

type SignalsViewProps = {
  lang: AppLang;
};

const REFRESH_MS = 60_000;

function impactBadgeClass(label: string): string {
  if (label === "Very High" || label === "High") {
    return "bg-rose-100 text-rose-700";
  }
  if (label === "Moderate") {
    return "bg-amber-100 text-amber-700";
  }
  return "bg-slate-200 text-slate-700";
}

function impactCardClass(label: string): string {
  if (label === "Very High" || label === "High") {
    return "border-rose-200/70 bg-rose-50/28";
  }
  if (label === "Moderate") {
    return "border-amber-200/70 bg-amber-50/25";
  }
  return "border-slate-200/70 bg-white/56";
}

function impactAccentClass(label: string): string {
  if (label === "Very High" || label === "High") {
    return "bg-rose-500/80";
  }
  if (label === "Moderate") {
    return "bg-amber-500/80";
  }
  return "bg-slate-500/75";
}

function formatDateTime(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return "--";
  }
  return parsed.toLocaleString();
}

export default function SignalsView({ lang }: SignalsViewProps) {
  const [data, setData] = useState<LiveSignalsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState<boolean>(false);

  const copy = APP_COPY[lang];

  const loadSignals = useCallback(
    async (silent: boolean) => {
      if (silent) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }
      setError(null);

      try {
        const response = await fetchSignals({
          limit: 24,
          refresh: true,
          lang
        });
        setData(response);
      } catch (loadError) {
        const message =
          loadError instanceof Error ? loadError.message : "Unable to load live signals.";
        setError(message);
      } finally {
        if (silent) {
          setRefreshing(false);
        } else {
          setLoading(false);
        }
      }
    },
    [lang]
  );

  useEffect(() => {
    void loadSignals(false);
  }, [loadSignals]);

  useEffect(() => {
    const interval = setInterval(() => {
      void loadSignals(true);
    }, REFRESH_MS);

    return () => {
      clearInterval(interval);
    };
  }, [loadSignals]);

  const lastRefreshLabel = useMemo(() => {
    if (!data?.last_refresh_at) {
      return "--";
    }
    return formatDateTime(data.last_refresh_at);
  }, [data?.last_refresh_at]);

  return (
    <section className="mx-auto w-full max-w-6xl">
      <motion.header
        className="mb-6"
        variants={fadeInUp(0)}
        initial="hidden"
        animate="show"
      >
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">{copy.navSignals}</p>
        <h1 className="mt-2 font-display text-4xl font-semibold tracking-tight text-slate-900 sm:text-5xl">
          {copy.signalsHeading}
        </h1>
        <p className="mt-3 max-w-3xl text-base text-slate-600 sm:text-lg">{copy.signalsSubheading}</p>
      </motion.header>

      <motion.div
        className="mb-6 rounded-[1.5rem] bg-white/72 p-4 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)] sm:p-5"
        variants={fadeInUp(0)}
        initial="hidden"
        animate="show"
      >
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-slate-600 sm:text-sm">
          <span>{copy.signalsAutoRefresh}</span>
          <span>
            {copy.signalsLastRefresh}: <span className="font-medium text-slate-900">{lastRefreshLabel}</span>
          </span>
          <span>
            {copy.signalsWindow}: <span className="font-medium text-slate-900">{data?.window_hours ?? "--"}h</span>
          </span>
          {refreshing ? <span className="text-violet-700">{copy.signalsRefreshing}</span> : null}
        </div>
      </motion.div>

      {loading ? (
        <div className="space-y-4">
          {[0, 1, 2].map((item) => (
            <div
              key={item}
              className="rounded-[1.75rem] bg-white/70 p-6 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)]"
            >
              <div className="skeleton-strip h-5 w-2/3" />
              <div className="skeleton-strip mt-3 h-4 w-1/3" />
            </div>
          ))}
        </div>
      ) : null}

      {error ? (
        <div className="rounded-[1.5rem] bg-red-500/10 p-5 text-sm text-slate-800">
          <p className="font-semibold">{copy.searchFailed}</p>
          <p className="mt-1">{error}</p>
        </div>
      ) : null}

      {!loading && !error && data && data.results.length === 0 ? (
        <div className="rounded-[1.5rem] bg-white/70 p-6 text-sm text-slate-700">{copy.signalsNoResults}</div>
      ) : null}

      {!loading && !error && data && data.results.length > 0 ? (
        <AnimatePresence>
          <motion.div
            className="space-y-4"
            variants={staggerChildren(0.05)}
            initial="hidden"
            animate="show"
          >
            {data.results.map((item) => {
              const openArticleUrl = resolveArticleUrl({
                rawUrl: item.url,
                title: item.title,
                sourceName: item.source.name,
                sourceDomain: item.source.domain
              });
              return (
                <motion.article
                  key={item.id}
                  variants={fadeInUp(0)}
                  className={`relative overflow-hidden rounded-[1.75rem] border p-6 backdrop-blur-xl shadow-[0_24px_64px_-30px_rgba(39,20,92,0.36)] ${impactCardClass(item.impact_label)}`}
                >
                  <div className={`absolute inset-x-0 top-0 h-[3px] ${impactAccentClass(item.impact_label)}`} />
                  <div className="pointer-events-none absolute inset-0 bg-white/18" />

                  <div className="relative flex flex-wrap items-start justify-between gap-3">
                    <h2 className="max-w-4xl font-display text-2xl font-semibold leading-8 text-slate-900">
                      {item.title}
                    </h2>
                    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${impactBadgeClass(item.impact_label)}`}>
                      {copy.signalsImpact}: {localizeConfidenceLabel(item.impact_label, lang)} ({item.impact_score.toFixed(1)})
                    </span>
                  </div>

                  <p className="relative mt-2 text-sm text-slate-600">
                    {item.company.name}
                    {item.company.ticker ? ` (${item.company.ticker})` : ""} | {item.source.name} | {formatDateTime(item.published_at)}
                  </p>

                  <div className="relative mt-4 grid gap-3 md:grid-cols-2">
                    <div className="rounded-2xl border border-slate-200/60 bg-white/72 p-3 backdrop-blur-md">
                      <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.signalsIndependentSources}</p>
                      <p className="mt-1 text-sm font-semibold text-slate-900">{item.independent_sources}</p>
                      <p className="mt-2 text-xs text-slate-600">{item.reason}</p>
                    </div>
                    <div className="rounded-2xl border border-slate-200/60 bg-white/72 p-3 backdrop-blur-md">
                      <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.signalsCredibilityPanel}</p>
                      <p className="mt-1 text-sm font-semibold text-slate-900">
                        {localizeConfidenceLabel(item.credibility.label, lang)} ({item.credibility.score.toFixed(2)})
                      </p>
                      <p className="mt-2 text-xs text-slate-600">{item.credibility.explanation}</p>
                    </div>
                  </div>

                  <a
                    href={openArticleUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="relative mt-4 inline-block text-xs font-semibold text-violet-700 underline decoration-violet-300 underline-offset-4"
                  >
                    {copy.openSourceArticle}
                  </a>
                </motion.article>
              );
            })}
          </motion.div>
        </AnimatePresence>
      ) : null}
    </section>
  );
}
