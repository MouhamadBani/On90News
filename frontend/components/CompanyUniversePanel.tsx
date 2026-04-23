import { APP_COPY, type AppLang } from "@/lib/i18n";
import type { CompanyUniversePreview } from "@/lib/types";

type CompanyUniversePanelProps = {
  preview: CompanyUniversePreview;
  lang: AppLang;
};

export default function CompanyUniversePanel({ preview, lang }: CompanyUniversePanelProps) {
  const copy = APP_COPY[lang];

  return (
    <section className="rounded-[1.75rem] bg-white/70 p-5 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)] sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.company}</p>
          <p className="mt-1 text-sm font-semibold text-slate-900">{preview.total_companies}</p>
        </div>
        <p className="text-xs text-slate-600">
          {preview.displayed_companies}/{preview.total_companies}
        </p>
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {preview.companies.map((company) => (
          <span
            key={`${company.id}-${company.name}`}
            className="rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-700 shadow-[0_10px_20px_-18px_rgba(20,10,60,0.4)]"
          >
            {company.name}
            {company.ticker ? ` (${company.ticker})` : ""}
          </span>
        ))}
      </div>

      <p className="mt-3 text-xs text-slate-600">{copy.viewAllCompaniesHint}</p>
    </section>
  );
}
