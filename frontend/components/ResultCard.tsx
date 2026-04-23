import { motion } from "framer-motion";

import { resolveArticleUrl } from "@/lib/articleUrl";
import { APP_COPY, localizeConfidenceLabel, type AppLang } from "@/lib/i18n";
import { hoverLift } from "@/lib/motion";
import type { ArticleResult } from "@/lib/types";

type ResultCardProps = {
  result: ArticleResult;
  lang: AppLang;
};

function credibilityPillClass(label: string): string {
  if (label === "Very High" || label === "High") {
    return "pill pill-high";
  }
  if (label === "Moderate") {
    return "pill pill-moderate";
  }
  return "pill pill-low";
}

export default function ResultCard({ result, lang }: ResultCardProps) {
  const publishedDate = new Date(result.published_at).toLocaleDateString();
  const clusterCredibility = result.cluster?.credibility;
  const copy = APP_COPY[lang];

  const openArticleUrl = resolveArticleUrl({
    rawUrl: result.url,
    title: result.title,
    sourceName: result.source.name,
    sourceDomain: result.source.domain
  });

  return (
    <motion.article
      className="rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)]"
      variants={hoverLift}
      initial="rest"
      whileHover="hover"
      animate="rest"
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="max-w-3xl">
          <h2 className="font-display text-2xl font-semibold leading-8 text-slate-900">{result.title}</h2>
          <p className="mt-2 text-sm tracking-[0.02em] text-slate-600">
            {result.source.name} · {copy.tierPrefix} {result.source.tier} · {publishedDate}
            {result.source.is_official ? ` · ${copy.officialSource}` : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {typeof result.ranking_score === "number" ? (
            <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-slate-800 shadow-[0_10px_26px_-22px_rgba(20,10,60,0.55)]">
              {copy.rank} {result.ranking_score.toFixed(2)}
            </span>
          ) : null}

          <span className={credibilityPillClass(result.credibility.label)}>{localizeConfidenceLabel(result.credibility.label, lang)}</span>

          <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-violet-700 shadow-[0_10px_26px_-22px_rgba(20,10,60,0.55)]">
            {copy.score} {result.credibility.score.toFixed(2)}
          </span>
        </div>
      </div>

      <div className="mt-5 grid gap-3 text-sm text-slate-600 md:grid-cols-3">
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.company}</p>
          <p className="mt-1 font-medium text-slate-900">
            {result.company.name}
            {result.company.ticker ? ` (${result.company.ticker})` : ""}
          </p>
        </div>

        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.cluster}</p>
          <p className="mt-1 font-medium text-slate-900">{result.cluster?.topic ?? result.cluster_topic ?? copy.unclustered}</p>
          {result.cluster ? (
            <p className="mt-1 text-xs text-slate-600">
              {result.cluster.article_count} {copy.articles} · {result.cluster.unique_source_count} {copy.sources}
            </p>
          ) : null}
        </div>

        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.tierMix}</p>
          <p className="mt-1 font-medium text-slate-900">
            T1 {result.credibility.tier_breakdown.tier_1} · T2 {result.credibility.tier_breakdown.tier_2} · T3 {" "}
            {result.credibility.tier_breakdown.tier_3}
          </p>
        </div>
      </div>

      {result.summary ? <p className="mt-4 text-sm leading-7 text-slate-800">{result.summary}</p> : null}

      {clusterCredibility ? (
        <div className="mt-4 rounded-2xl bg-slate-50/85 p-4">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.clusterCredibility}</p>
          <p className="mt-1 text-sm font-semibold text-slate-900">
            {localizeConfidenceLabel(clusterCredibility.label, lang)} ({clusterCredibility.score.toFixed(2)})
          </p>
          <p className="mt-1 text-xs text-slate-600">
            {copy.independentSources}: {clusterCredibility.independent_source_count} · {copy.reports}: {clusterCredibility.article_count}
          </p>
          <p className="mt-2 text-sm leading-7 text-slate-800">{clusterCredibility.explanation}</p>

          {result.cluster?.impact ? (
            <p className="mt-2 text-xs text-slate-700">
              {copy.impactLabel}: {result.cluster.impact.label} ({result.cluster.impact.score.toFixed(1)})
            </p>
          ) : null}
          {result.cluster?.contradiction ? (
            <p className="mt-1 text-xs text-slate-700">
              {copy.contradictionLabel}: {result.cluster.contradiction.label} (
              {result.cluster.contradiction.score.toFixed(2)})
            </p>
          ) : null}
        </div>
      ) : null}

      <div className="mt-4 rounded-2xl bg-slate-50/85 p-4">
        <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.articleCredibility}</p>
        <p className="mt-2 text-sm leading-7 text-slate-800">{result.credibility.explanation}</p>

        {result.ranking_explanation ? (
          <p className="mt-2 text-xs text-slate-600">
            {copy.rankingRationale}: {result.ranking_explanation}
          </p>
        ) : null}

        <a
          href={openArticleUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-3 inline-block text-xs font-semibold text-violet-700 underline decoration-violet-300 underline-offset-4"
        >
          {copy.openSourceArticle}
        </a>
      </div>
    </motion.article>
  );
}

