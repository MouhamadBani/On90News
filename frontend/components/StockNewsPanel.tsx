import { resolveArticleUrl } from "@/lib/articleUrl";
import { APP_COPY, type AppLang } from "@/lib/i18n";
import type { ArticleResult } from "@/lib/types";

type StockNewsPanelProps = {
  items: ArticleResult[];
  lang: AppLang;
};

function formatDayMonthYear(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "--";
  }
  const day = String(date.getUTCDate()).padStart(2, "0");
  const month = String(date.getUTCMonth() + 1).padStart(2, "0");
  const year = date.getUTCFullYear();
  return `${day}/${month}/${year}`;
}

export default function StockNewsPanel({ items, lang }: StockNewsPanelProps) {
  const copy = APP_COPY[lang];

  return (
    <section className="rounded-[1.75rem] bg-white/72 p-6 shadow-[0_18px_42px_-30px_rgba(25,10,70,0.2)]">
      <div>
        <h3 className="mt-1 font-display text-2xl font-semibold text-slate-900">{copy.latestMarketStories}</h3>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-2">
        {items.map((item) => {
          const openArticleUrl = resolveArticleUrl({
            rawUrl: item.url,
            title: item.title,
            sourceName: item.source.name,
            sourceDomain: item.source.domain
          });
          const publishedDate = formatDayMonthYear(item.published_at);

          return (
            <article key={item.id} className="rounded-2xl bg-slate-50/85 p-4">
              <p className="text-xs text-slate-600">
                {item.source.name} | {publishedDate}
              </p>
              <h4 className="mt-1 text-sm font-semibold leading-6 text-slate-900">{item.title}</h4>
              {item.summary ? <p className="mt-2 text-sm leading-6 text-slate-700">{item.summary}</p> : null}
              <a
                href={openArticleUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-2 inline-block text-xs font-semibold text-violet-700 underline decoration-violet-300 underline-offset-4"
              >
                {copy.openSourceArticle}
              </a>
            </article>
          );
        })}
      </div>
    </section>
  );
}
