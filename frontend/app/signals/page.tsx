import NavBar from "@/components/ui/NavBar";
import SignalsView from "@/components/SignalsView";
import { normalizeLang } from "@/lib/i18n";

type SignalsPageProps = {
  searchParams?: {
    lang?: string;
  };
};

export default function SignalsPage({ searchParams }: SignalsPageProps) {
  const lang = normalizeLang(
    typeof searchParams?.lang === "string" ? searchParams.lang : undefined
  );

  return (
    <div className="min-h-screen bg-[#fcfbff] text-slate-900">
      <NavBar lang={lang} />
      <main className="mx-auto w-full px-4 pb-14 pt-6 sm:px-6 sm:pb-16 sm:pt-8 lg:px-12 xl:px-16">
        <SignalsView lang={lang} />
      </main>
    </div>
  );
}
