import ResultsView from "@/components/ResultsView";
import NavBar from "@/components/ui/NavBar";
import { normalizeLang } from "@/lib/i18n";

type ResultsPageProps = {
  searchParams?: {
    q?: string;
    company?: string;
    lang?: string;
  };
};

export default function ResultsPage({ searchParams }: ResultsPageProps) {
  const query = typeof searchParams?.q === "string" ? searchParams.q : "";
  const company = typeof searchParams?.company === "string" ? searchParams.company : "";
  const lang = normalizeLang(typeof searchParams?.lang === "string" ? searchParams.lang : undefined);

  return (
    <div className="min-h-screen bg-[#fcfbff] text-slate-900">
      <NavBar lang={lang} />
      <ResultsView query={query} company={company} lang={lang} />
    </div>
  );
}
