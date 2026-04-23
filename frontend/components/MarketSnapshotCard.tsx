import { motion } from "framer-motion";

import { APP_COPY, localizeConfidenceLabel, type AppLang } from "@/lib/i18n";
import { hoverLift } from "@/lib/motion";
import type { MarketSnapshot } from "@/lib/types";

type MarketSnapshotCardProps = {
  snapshot: MarketSnapshot;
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

export default function MarketSnapshotCard({ snapshot, lang }: MarketSnapshotCardProps) {
  const copy = APP_COPY[lang];

  return (
    <motion.section
      className="rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_40px_-30px_rgba(25,10,70,0.2)] backdrop-blur-lg sm:p-7"
      variants={hoverLift}
      initial="rest"
      whileHover="hover"
      animate="rest"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-[0.2em] text-violet-700">
            {copy.stockMarketSnapshot}
          </p>
          <h2 className="mt-2 font-display text-[1.8rem] font-semibold text-slate-900 sm:text-[2rem]">
            {snapshot.title}
          </h2>
          <p className="mt-1 text-sm text-slate-600">{copy.stockMarketFirst}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className={confidencePillClass(snapshot.confidence_label)}>{localizeConfidenceLabel(snapshot.confidence_label, lang)}</span>
          <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-violet-700 shadow-[0_10px_26px_-22px_rgba(20,10,60,0.55)]">
            {copy.score} {snapshot.credibility_score.toFixed(2)}
          </span>
        </div>
      </div>

      <p className="mt-4 text-sm leading-7 text-slate-800">{snapshot.summary}</p>

      <div className="mt-4 grid gap-3 text-sm text-slate-700 sm:grid-cols-3">
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.articles}</p>
          <p className="mt-1 font-semibold text-slate-900">{snapshot.total_articles}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.company}</p>
          <p className="mt-1 font-semibold text-slate-900">{snapshot.unique_companies}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-3">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.independentSources}</p>
          <p className="mt-1 font-semibold text-slate-900">{snapshot.independent_sources}</p>
        </div>
      </div>

      {snapshot.top_companies.length > 0 ? (
        <div className="mt-4">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.topTrackedCompanies}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {snapshot.top_companies.map((company) => (
              <span
                key={`${company.id}-${company.name}`}
                className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-slate-700 shadow-[0_10px_20px_-18px_rgba(20,10,60,0.4)]"
              >
                {company.name}
                {company.ticker ? ` (${company.ticker})` : ""}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="mt-4 rounded-2xl bg-slate-50/85 p-4">
        <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.marketCoverage}</p>
        <p className="mt-2 text-sm leading-7 text-slate-800">{snapshot.explanation}</p>
      </div>
    </motion.section>
  );
}
