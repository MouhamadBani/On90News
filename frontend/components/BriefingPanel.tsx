import { motion } from "framer-motion";

import { resolveArticleUrl } from "@/lib/articleUrl";
import { APP_COPY, localizeConfidenceLabel, type AppLang } from "@/lib/i18n";
import { fadeInUp, staggerChildren } from "@/lib/motion";
import type { BriefingResponse } from "@/lib/types";

type BriefingPanelProps = {
  briefing: BriefingResponse;
  lang: AppLang;
};

function confidenceClass(label: BriefingResponse["confidence_label"]): string {
  if (label === "Very High" || label === "High") {
    return "pill pill-high";
  }
  if (label === "Moderate") {
    return "pill pill-moderate";
  }
  return "pill pill-low";
}

export default function BriefingPanel({ briefing, lang }: BriefingPanelProps) {
  const topSources = Array.from(new Set(briefing.evidence_items.map((item) => item.source))).slice(0, 6);
  const copy = APP_COPY[lang];

  return (
    <motion.section
      className="mx-auto mb-6 w-full max-w-6xl rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)] md:p-7"
      variants={fadeInUp(0)}
      initial="hidden"
      animate="show"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.18em] text-slate-500">{copy.executiveBrief}</p>
          <h2 className="mt-1 font-display text-3xl font-semibold leading-10 text-slate-900">{briefing.summary.headline}</h2>
          {briefing.cluster_topic ? <p className="mt-1 text-sm text-slate-600">{copy.cluster}: {briefing.cluster_topic}</p> : null}
        </div>
        <span className={confidenceClass(briefing.confidence_label)}>{localizeConfidenceLabel(briefing.confidence_label, lang)}</span>
      </div>

      <p className="mt-4 text-sm leading-7 text-slate-800">{briefing.summary.executive_summary}</p>

      <div className="mt-5 grid gap-3 text-sm md:grid-cols-3">
        <div className="rounded-2xl bg-slate-50/85 p-4">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.independentSources}</p>
          <p className="mt-1 text-lg font-semibold text-slate-900">{briefing.source_breakdown.independent_sources}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-4">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.officialSupport}</p>
          <p className="mt-1 text-lg font-semibold text-slate-900">{briefing.source_breakdown.official_sources}</p>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-4">
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.evidenceItems}</p>
          <p className="mt-1 text-lg font-semibold text-slate-900">{briefing.source_breakdown.total_evidence_items}</p>
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div className="rounded-2xl bg-slate-50/85 p-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{copy.keySignals}</p>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-7 text-slate-800">
            {briefing.summary.key_signals.map((signal) => (
              <li key={signal}>{signal}</li>
            ))}
          </ul>
        </div>
        <div className="rounded-2xl bg-slate-50/85 p-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{copy.credibilityLogic}</p>
          <p className="mt-2 text-sm leading-7 text-slate-800">{briefing.summary.credibility_assessment}</p>
          <p className="mt-3 text-xs text-slate-600">
            {copy.tierMixLabel}: T1 {briefing.source_breakdown.tier_1} · T2 {briefing.source_breakdown.tier_2} · T3 {briefing.source_breakdown.tier_3}
          </p>
        </div>
      </div>

      {briefing.summary.uncertainty_note ? (
        <div className="mt-5 rounded-2xl bg-amber-500/10 p-4">
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-900">{copy.uncertaintyNote}</p>
          <p className="mt-1 text-sm leading-7 text-slate-800">{briefing.summary.uncertainty_note}</p>
        </div>
      ) : null}

      <div className="mt-5">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{copy.topSupportingSources}</p>
        <p className="mt-2 text-sm leading-7 text-slate-800">{topSources.join(" · ") || "N/A"}</p>
      </div>

      <div className="mt-5 rounded-2xl bg-slate-50/85 p-4">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{copy.evidenceHighlights}</p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm leading-7 text-slate-800">
          {briefing.summary.evidence_highlights.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>

      <div className="mt-6">
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{copy.evidenceArticles}</p>

        <motion.div className="mt-3 space-y-3" variants={staggerChildren(0.05)} initial="hidden" animate="show">
          {briefing.evidence_items.map((item) => {
            const publishedDate = new Date(item.published_at).toLocaleDateString();
            const openEvidenceUrl = resolveArticleUrl({
              rawUrl: item.url,
              title: item.title,
              sourceName: item.source
            });

            return (
              <motion.article
                key={`${item.article_id}-${item.url}`}
                className="rounded-2xl bg-slate-50/85 p-4"
                variants={fadeInUp(0)}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <h3 className="text-sm font-semibold leading-6 text-slate-900">{item.title}</h3>
                  {typeof item.ranking_score === "number" ? (
                    <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-slate-800 shadow-[0_10px_26px_-22px_rgba(20,10,60,0.55)]">
                      {copy.rank} {item.ranking_score.toFixed(2)}
                    </span>
                  ) : null}
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  {item.source} ({copy.tierPrefix} {item.source_tier}) · {publishedDate}
                  {item.is_official_source ? ` · ${copy.officialSource}` : ""}
                </p>
                {item.cluster_topic ? <p className="mt-1 text-xs text-slate-600">{copy.cluster}: {item.cluster_topic}</p> : null}
                {item.snippet ? <p className="mt-2 text-sm leading-7 text-slate-800">{item.snippet}</p> : null}
                <p className="mt-2 text-xs text-slate-600">{item.matched_reason}</p>
                <a
                  href={openEvidenceUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-2 inline-block text-xs font-semibold text-violet-700 underline decoration-violet-300 underline-offset-4"
                >
                  {copy.openSourceArticle}
                </a>
              </motion.article>
            );
          })}
        </motion.div>
      </div>
    </motion.section>
  );
}

