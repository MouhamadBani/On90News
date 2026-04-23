import { motion } from "framer-motion";

import { APP_COPY, type AppLang } from "@/lib/i18n";
import { fadeInUp } from "@/lib/motion";
import type { AlertEvent } from "@/lib/types";

type AlertsPanelProps = {
  alerts: AlertEvent[];
  lang: AppLang;
};

function severityClass(severity: string): string {
  if (severity === "high") {
    return "pill pill-low";
  }
  if (severity === "medium") {
    return "pill pill-moderate";
  }
  return "pill pill-high";
}

export default function AlertsPanel({ alerts, lang }: AlertsPanelProps) {
  const copy = APP_COPY[lang];
  if (alerts.length === 0) {
    return null;
  }

  return (
    <motion.section
      className="mx-auto mb-6 w-full max-w-6xl rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)]"
      variants={fadeInUp(0)}
      initial="hidden"
      animate="show"
    >
      <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.alertsPanel}</p>
      <div className="mt-3 space-y-3">
        {alerts.slice(0, 6).map((alert) => (
          <article key={alert.id} className="rounded-2xl bg-slate-50/85 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-900">{alert.title}</h3>
              <span className={severityClass(alert.severity)}>{alert.severity.toUpperCase()}</span>
            </div>
            <p className="mt-2 text-sm leading-7 text-slate-800">{alert.message}</p>
          </article>
        ))}
      </div>
    </motion.section>
  );
}

