import { motion } from "framer-motion";

import { APP_COPY, localizeConfidenceLabel, type AppLang } from "@/lib/i18n";
import { hoverLift } from "@/lib/motion";
import type { ClusterResult } from "@/lib/types";

type ClusterResultCardProps = {
  result: ClusterResult;
  lang: AppLang;
};

function confidencePillClass(label: string): string {
  if (label === "Very High" || label === "High") {
    return "pill pill-high";
  }
  if (label === "Moderate") {
    return "pill pill-moderate";
  }
  return "pill pill-low";
}

export default function ClusterResultCard({ result, lang }: ClusterResultCardProps) {
  const copy = APP_COPY[lang];
  const cluster = result.cluster;

  return (
    <motion.article
      className="rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)]"
      variants={hoverLift}
      initial="rest"
      whileHover="hover"
      animate="rest"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.clusterIntelligence}</p>
          <h3 className="mt-1 font-display text-2xl font-semibold text-slate-900">{cluster.topic}</h3>
        </div>

        <div className="flex items-center gap-2">
          <span className={confidencePillClass(cluster.credibility.label)}>
            {localizeConfidenceLabel(cluster.credibility.label, lang)}
          </span>
          <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-slate-800 shadow-[0_10px_26px_-22px_rgba(20,10,60,0.55)]">
            {copy.rank} {result.ranking_score.toFixed(2)}
          </span>
        </div>
      </div>

      {cluster.summary ? <p className="mt-4 text-sm leading-7 text-slate-800">{cluster.summary}</p> : null}

      <div className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.articles}</p>
          <p className="mt-1 font-semibold text-slate-900">{cluster.article_count}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.sources}</p>
          <p className="mt-1 font-semibold text-slate-900">{cluster.unique_source_count}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.score}</p>
          <p className="mt-1 font-semibold text-slate-900">{cluster.credibility.score.toFixed(2)}</p>
        </div>
      </div>

      {cluster.impact || cluster.contradiction ? (
        <div className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
          {cluster.impact ? (
            <div className="rounded-2xl bg-slate-50/85 p-3">
              <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.impactLabel}</p>
              <p className="mt-1 font-semibold text-slate-900">
                {cluster.impact.label} ({cluster.impact.score.toFixed(1)})
              </p>
              <p className="mt-1 text-xs text-slate-600">{cluster.impact.explanation}</p>
            </div>
          ) : null}
          {cluster.contradiction ? (
            <div className="rounded-2xl bg-slate-50/85 p-3">
              <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.contradictionLabel}</p>
              <p className="mt-1 font-semibold text-slate-900">
                {cluster.contradiction.label} ({cluster.contradiction.score.toFixed(2)})
              </p>
              <p className="mt-1 text-xs text-slate-600">{cluster.contradiction.explanation}</p>
            </div>
          ) : null}
        </div>
      ) : null}

      <div className="mt-4 rounded-2xl bg-slate-50/85 p-4">
        <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.matchedSignals}</p>
        {result.matched_fields.length > 0 ? (
          <div className="mt-2 flex flex-wrap gap-2">
            {result.matched_fields.map((field) => (
              <span
                key={field}
                className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-slate-700"
              >
                {field}
              </span>
            ))}
          </div>
        ) : (
          <p className="mt-2 text-xs text-slate-600">n/a</p>
        )}
      </div>
    </motion.article>
  );
}
