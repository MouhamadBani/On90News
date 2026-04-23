import { APP_COPY, type AppLang } from "@/lib/i18n";
import type { QueryUnderstanding } from "@/lib/types";

type QueryResearchPanelProps = {
  queryUnderstanding: QueryUnderstanding;
  lang: AppLang;
};

function normalizeFilterBadges(queryUnderstanding: QueryUnderstanding, copy: (typeof APP_COPY)[AppLang]) {
  const badges = [...queryUnderstanding.request_types];
  if (queryUnderstanding.listed_only) {
    badges.push(copy.listedOnlyLabel);
  }
  if (queryUnderstanding.global_scope) {
    badges.push(copy.globalScopeLabel);
  }
  if (queryUnderstanding.strict_official_sources) {
    badges.push(copy.strictOfficialLabel);
  }
  return Array.from(new Set(badges));
}

export default function QueryResearchPanel({ queryUnderstanding, lang }: QueryResearchPanelProps) {
  const copy = APP_COPY[lang];
  const keywords = queryUnderstanding.keywords ?? [];
  const filterBadges = normalizeFilterBadges(queryUnderstanding, copy);

  return (
    <section className="mx-auto mb-6 w-full max-w-6xl rounded-[1.75rem] bg-white/72 p-5 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)] sm:p-6">
      <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.researchFocusTitle}</p>
      <p className="mt-1 text-sm text-slate-700">{copy.researchFocusSubtitle}</p>

      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <div>
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.nlpKeywords}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {keywords.length > 0 ? (
              keywords.map((keyword) => (
                <span
                  key={keyword}
                  className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700"
                >
                  {keyword}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-500">n/a</span>
            )}
          </div>
        </div>

        <div>
          <p className="text-[11px] uppercase tracking-[0.16em] text-slate-500">{copy.nlpFilters}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {filterBadges.length > 0 ? (
              filterBadges.map((badge) => (
                <span
                  key={badge}
                  className="rounded-full bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-800"
                >
                  {badge}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-500">n/a</span>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
