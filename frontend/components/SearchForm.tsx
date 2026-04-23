"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { useRouter } from "next/navigation";

import { APP_COPY, type AppLang } from "@/lib/i18n";
import { fadeInUp, staggerChildren } from "@/lib/motion";
import { cn } from "@/lib/utils";

type SearchFormProps = {
  initialQuery?: string;
  initialCompany?: string;
  variant?: "hero" | "inline";
  submitLabel?: string;
  lang: AppLang;
};

const QUICK_QUERY_SUGGESTIONS = [
  "official listed global reports on Tesla delivery risk",
  "official reports on Nvidia export controls",
  "Apple supply chain issues this month"
];

const KEYWORD_STOPWORDS = new Set([
  "the",
  "and",
  "with",
  "this",
  "that",
  "from",
  "about",
  "latest",
  "official",
  "credible",
  "news",
  "reports",
  "report",
  "sur",
  "avec",
  "pour",
  "dans",
  "les",
  "des",
  "une",
  "officiel",
  "credibles"
]);

function extractKeywords(rawQuery: string): string[] {
  const tokens = rawQuery
    .toLowerCase()
    .split(/[^a-z0-9^.-]+/i)
    .map((token) => token.trim())
    .filter((token) => token.length >= 2)
    .filter((token) => !KEYWORD_STOPWORDS.has(token));

  const deduped: string[] = [];
  for (const token of tokens) {
    if (!deduped.includes(token)) {
      deduped.push(token);
    }
  }
  return deduped.slice(0, 8);
}

export default function SearchForm({
  initialQuery = "",
  initialCompany = "",
  variant = "hero",
  submitLabel,
  lang
}: SearchFormProps) {
  const router = useRouter();
  const [query, setQuery] = useState(initialQuery);
  const [company, setCompany] = useState(initialCompany);
  const copy = APP_COPY[lang];
  const isInline = variant === "inline";
  const detectedKeywords = useMemo(() => extractKeywords(query), [query]);

  useEffect(() => {
    setQuery(initialQuery);
  }, [initialQuery]);

  useEffect(() => {
    setCompany(initialCompany);
  }, [initialCompany]);

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmedQuery = query.trim();
    if (!trimmedQuery) {
      return;
    }

    const params = new URLSearchParams();
    params.set("q", trimmedQuery);
    params.set("lang", lang);
    if (company.trim()) {
      params.set("company", company.trim());
    }
    router.push(`/results?${params.toString()}`);
  };

  const resolvedButtonLabel = submitLabel ?? copy.analyze;

  return (
    <motion.form
      onSubmit={onSubmit}
      className={cn("space-y-3", isInline ? "mx-auto w-full max-w-[1600px]" : "")}
      variants={fadeInUp(0)}
      initial="hidden"
      animate="show"
    >
      {isInline ? (
        <>
          <div className="mx-auto flex w-full max-w-6xl flex-col gap-3 sm:flex-row">
            <label htmlFor={`query-${variant}`} className="sr-only">
              {copy.searchFieldLabel}
            </label>
            <div className="relative flex-1">
              <span className="pointer-events-none absolute left-5 top-1/2 -translate-y-1/2 text-slate-400">
                <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
                  <path
                    d="M21 21L16.7 16.7M18 11C18 14.866 14.866 18 11 18C7.13401 18 4 14.866 4 11C4 7.13401 7.13401 4 11 4C14.866 4 18 7.13401 18 11Z"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                  />
                </svg>
              </span>

              <input
                id={`query-${variant}`}
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder={copy.searchPlaceholder}
                className="h-12 w-full rounded-full bg-slate-100 pl-12 pr-5 text-[16px] text-slate-900 outline-none placeholder:text-slate-400 ring-0 focus:ring-2 focus:ring-violet-300/75 sm:h-14 sm:px-6 sm:pl-14 sm:text-[18px]"
                required
              />
            </div>

            <motion.button
              whileHover={{ y: -2 }}
              whileTap={{ y: 0 }}
              type="submit"
              className="h-12 rounded-full bg-slate-900 px-6 text-sm font-semibold text-white transition-colors hover:bg-violet-700 sm:h-14 sm:px-7 sm:text-base"
            >
              {resolvedButtonLabel}
            </motion.button>
          </div>

          <div className="mx-auto w-full max-w-6xl rounded-2xl bg-white/70 px-4 py-3">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
              {copy.detectedKeywords}
            </p>
            {detectedKeywords.length > 0 ? (
              <div className="mt-2 flex flex-wrap gap-2">
                {detectedKeywords.map((keyword) => (
                  <span
                    key={keyword}
                    className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700"
                  >
                    {keyword}
                  </span>
                ))}
              </div>
            ) : (
              <p className="mt-2 text-xs text-slate-500">{copy.noKeywordsDetected}</p>
            )}
          </div>

          <div className="mx-auto flex w-full max-w-5xl flex-col gap-2 sm:flex-row sm:items-center">
            <label htmlFor={`company-${variant}`} className="sr-only">
              {copy.companyFieldLabel}
            </label>
            <input
              id={`company-${variant}`}
              value={company}
              onChange={(event) => setCompany(event.target.value)}
              placeholder={copy.companyPlaceholder}
              className="h-11 flex-1 rounded-full bg-slate-100 px-5 text-[15px] text-slate-900 outline-none placeholder:text-slate-400 ring-0 focus:ring-2 focus:ring-violet-300/75 sm:h-12 sm:text-[16px]"
            />
          </div>
        </>
      ) : (
        <div className="rounded-3xl bg-white/70 p-4 shadow-[0_16px_40px_-30px_rgba(25,10,70,0.2)]">
          <div className="grid gap-3 md:grid-cols-12">
            <div className="md:col-span-7">
              <label
                htmlFor={`query-${variant}`}
                className="mb-2 block text-[11px] font-medium uppercase tracking-[0.22em] text-slate-500"
              >
                {copy.searchFieldLabel}
              </label>
              <input
                id={`query-${variant}`}
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder={copy.searchPlaceholder}
                className="h-12 w-full rounded-xl bg-slate-100 px-4 text-[0.94rem] text-slate-900 outline-none ring-0 placeholder:text-slate-400 focus:ring-2 focus:ring-violet-300/70"
                required
              />
            </div>
            <div className="md:col-span-3">
              <label
                htmlFor={`company-${variant}`}
                className="mb-2 block text-[11px] font-medium uppercase tracking-[0.22em] text-slate-500"
              >
                {copy.companyFieldLabel}
              </label>
              <input
                id={`company-${variant}`}
                value={company}
                onChange={(event) => setCompany(event.target.value)}
                placeholder={copy.companyPlaceholder}
                className="h-12 w-full rounded-xl bg-slate-100 px-4 text-[0.94rem] text-slate-900 outline-none ring-0 placeholder:text-slate-400 focus:ring-2 focus:ring-violet-300/70"
              />
            </div>
            <div className="md:col-span-2 md:self-end">
              <motion.button
                whileHover={{ y: -2 }}
                whileTap={{ y: 0 }}
                type="submit"
                className="h-12 w-full rounded-xl bg-violet-600 px-4 text-sm font-semibold text-white transition-colors hover:bg-violet-700"
              >
                {resolvedButtonLabel}
              </motion.button>
            </div>
          </div>

          <div className="mt-3 rounded-2xl bg-white/70 px-3 py-2">
            <p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-500">
              {copy.detectedKeywords}
            </p>
            {detectedKeywords.length > 0 ? (
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {detectedKeywords.map((keyword) => (
                  <span
                    key={keyword}
                    className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700"
                  >
                    {keyword}
                  </span>
                ))}
              </div>
            ) : (
              <p className="mt-1 text-[11px] text-slate-500">{copy.noKeywordsDetected}</p>
            )}
          </div>
        </div>
      )}

      {variant === "hero" ? (
        <motion.div
          className="flex flex-wrap gap-2"
          variants={staggerChildren(0.05, 0.04)}
          initial="hidden"
          animate="show"
        >
          {QUICK_QUERY_SUGGESTIONS.map((suggestion) => (
            <motion.button
              key={suggestion}
              type="button"
              variants={fadeInUp(0)}
              onClick={() => setQuery(suggestion)}
              className="rounded-full bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-[0_8px_28px_-22px_rgba(18,16,45,0.6)] transition-colors hover:text-slate-900"
            >
              {suggestion}
            </motion.button>
          ))}
        </motion.div>
      ) : null}
    </motion.form>
  );
}
