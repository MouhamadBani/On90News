import Link from "next/link";

import BrandLogo from "@/components/branding/BrandLogo";
import SearchForm from "@/components/SearchForm";
import NavBar from "@/components/ui/NavBar";
import { APP_COPY, normalizeLang } from "@/lib/i18n";

type HomePageProps = {
  searchParams?: {
    lang?: string;
  };
};

export default function HomePage({ searchParams }: HomePageProps) {
  const lang = normalizeLang(typeof searchParams?.lang === "string" ? searchParams.lang : undefined);
  const copy = APP_COPY[lang];

  return (
    <div className="min-h-screen bg-[#fcfbff] text-slate-900">
      <NavBar lang={lang} />

      <main className="mx-auto flex min-h-[calc(100vh-4rem)] w-full max-w-[980px] flex-col items-center justify-center px-4 pb-16 pt-8 sm:min-h-[calc(100vh-4.5rem)] sm:max-w-[1200px] sm:px-6 sm:pb-20 sm:pt-10 lg:min-h-[calc(100vh-5rem)] lg:max-w-none lg:px-12 lg:pb-24 xl:px-16">
        <section className="w-full text-center">
          <div className="flex justify-center">
            <BrandLogo href="" showWordmark={false} className="scale-[1.08] sm:scale-[1.4] lg:scale-[1.85]" />
          </div>

          <h1 className="mt-8 font-display text-5xl font-semibold tracking-tight text-slate-900 sm:mt-10 sm:text-6xl lg:text-7xl">
            {copy.heading}
          </h1>

          <p className="mx-auto mt-5 max-w-3xl text-lg leading-relaxed text-slate-700 sm:mt-6 sm:text-xl lg:max-w-4xl lg:text-2xl">
            {copy.subheading}
          </p>

          <p className="mt-3 text-base text-slate-500 sm:mt-4 sm:text-lg">{copy.supportingLine}</p>

          <div className="mt-8 sm:mt-10">
            <SearchForm variant="inline" submitLabel={copy.primaryCta} lang={lang} />
            <div className="mt-3 flex justify-center">
              <Link
                href={`/signals?lang=${lang}`}
                className="inline-flex h-11 items-center justify-center rounded-full bg-white px-6 text-sm font-semibold text-slate-700 shadow-[0_10px_30px_-24px_rgba(20,10,60,0.55)] transition-colors hover:text-slate-900 sm:h-12"
              >
                {copy.secondaryCta}
              </Link>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
