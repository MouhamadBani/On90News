import { motion } from "framer-motion";

import { APP_COPY, type AppLang } from "@/lib/i18n";
import { fadeInUp } from "@/lib/motion";
import type { CompanyRisk } from "@/lib/types";

type CompanyRiskPanelProps = {
  risks: CompanyRisk[];
  lang: AppLang;
};

function riskClass(label: CompanyRisk["label"]): string {
  if (label === "Critical" || label === "High") {
    return "pill pill-low";
  }
  if (label === "Medium") {
    return "pill pill-moderate";
  }
  return "pill pill-high";
}

export default function CompanyRiskPanel({ risks, lang }: CompanyRiskPanelProps) {
  const copy = APP_COPY[lang];
  if (risks.length === 0) {
    return null;
  }

  return (
    <motion.section
      className="mx-auto mb-6 w-full max-w-6xl rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)]"
      variants={fadeInUp(0)}
      initial="hidden"
      animate="show"
    >
      <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.companyRiskPanel}</p>
      <div className="mt-3 space-y-4">
        {risks.slice(0, 3).map((risk) => (
          <article key={`${risk.company.id}-${risk.snapshot_at}`} className="rounded-2xl bg-slate-50/85 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-slate-900">
                {risk.company.name}
                {risk.company.ticker ? ` (${risk.company.ticker})` : ""}
              </h3>
              <div className="flex items-center gap-2">
                <span className={riskClass(risk.label)}>{risk.label}</span>
                <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-slate-800">
                  {risk.score.toFixed(2)}
                </span>
              </div>
            </div>
            <p className="mt-2 text-xs text-slate-600">
              {copy.operationalRisk} {risk.dimensions.operational.toFixed(1)} · {copy.financialRisk}{" "}
              {risk.dimensions.financial.toFixed(1)} · {copy.regulatoryRisk}{" "}
              {risk.dimensions.regulatory.toFixed(1)} · {copy.reputationalRisk}{" "}
              {risk.dimensions.reputational.toFixed(1)}
            </p>
            <p className="mt-2 text-sm leading-7 text-slate-800">{risk.explanation}</p>
          </article>
        ))}
      </div>
    </motion.section>
  );
}

