import { motion } from "framer-motion";

import { APP_COPY, type AppLang } from "@/lib/i18n";
import { fadeInUp } from "@/lib/motion";
import type { TimelinePoint } from "@/lib/types";

type ClusterTimelinePanelProps = {
  clusterTopic: string | null;
  timeline: TimelinePoint[];
  lang: AppLang;
};

export default function ClusterTimelinePanel({
  clusterTopic,
  timeline,
  lang
}: ClusterTimelinePanelProps) {
  const copy = APP_COPY[lang];
  if (timeline.length === 0) {
    return null;
  }

  return (
    <motion.section
      className="mx-auto mb-6 w-full max-w-6xl rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)]"
      variants={fadeInUp(0)}
      initial="hidden"
      animate="show"
    >
      <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.timelinePanel}</p>
      {clusterTopic ? (
        <h3 className="mt-1 text-lg font-semibold text-slate-900">{clusterTopic}</h3>
      ) : null}
      <div className="mt-3 space-y-3">
        {timeline.map((point) => (
          <article key={point.id} className="rounded-2xl bg-slate-50/85 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs font-semibold text-slate-600">
                {new Date(point.snapshot_at).toLocaleString()}
              </p>
              {point.turning_point ? (
                <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-violet-700">
                  {point.turning_point}
                </span>
              ) : null}
            </div>
            <p className="mt-2 text-xs text-slate-600">
              {copy.score} {point.credibility_score.toFixed(2)} · {copy.impactLabel}{" "}
              {point.impact_score.toFixed(1)} · {copy.contradictionLabel}{" "}
              {point.contradiction_score.toFixed(2)}
            </p>
            <p className="mt-2 text-sm leading-7 text-slate-800">{point.explanation}</p>
          </article>
        ))}
      </div>
    </motion.section>
  );
}

