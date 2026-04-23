"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";

import { APP_COPY, type AppLang } from "@/lib/i18n";
import { cn } from "@/lib/utils";

type NavItem = {
  href: string;
  label: string;
};

type NavBarProps = {
  lang: AppLang;
};

function isActive(pathname: string, href: string): boolean {
  if (href === "/") {
    return pathname === "/";
  }
  return pathname.startsWith(href);
}

export default function NavBar({ lang }: NavBarProps) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const copy = APP_COPY[lang];

  const navItems: NavItem[] = [
    { href: "/", label: copy.navHome },
    { href: "/signals", label: copy.navSignals }
  ];

  const navHref = (href: string): string => `${href}?lang=${lang}`;

  const languageHref = (nextLang: AppLang): string => {
    const params = new URLSearchParams(searchParams.toString());
    params.set("lang", nextLang);
    const query = params.toString();
    return query ? `${pathname}?${query}` : pathname;
  };

  return (
    <header className="relative z-20 border-b border-slate-200/80 bg-white/90 backdrop-blur-sm">
      <div className="mx-auto flex h-[84px] w-full items-center justify-between px-4 sm:h-[90px] sm:px-8 lg:h-24 lg:px-12 xl:px-16">
        <Link
          href={navHref("/")}
          aria-label="One90News home"
          className="flex h-full items-center py-1.5 pr-3 sm:pr-5"
        >
          <span className="flex h-full items-center">
            <Image
              src="/branding/one90news-logo.svg"
              alt="One90News logo"
              width={128}
              height={128}
              priority
              className="h-full w-auto object-contain"
            />
          </span>
        </Link>

        <nav className="flex items-center gap-1 sm:gap-1.5" aria-label="Primary navigation">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={navHref(item.href)}
              className={cn(
                "rounded-full px-2.5 py-1.5 text-[11px] font-medium text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900 sm:px-3 sm:text-[12px]",
                isActive(pathname, item.href) && "font-semibold text-slate-900"
              )}
            >
              {item.label}
            </Link>
          ))}

          <div className="ml-1 inline-flex items-center gap-1 rounded-full bg-slate-100/80 px-2.5 py-1.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-500 sm:ml-2 sm:text-[11px]">
            <Link
              href={languageHref("en")}
              className={cn(
                "transition-colors hover:text-slate-900",
                lang === "en" ? "text-slate-900" : ""
              )}
            >
              EN
            </Link>
            <span aria-hidden="true">/</span>
            <Link
              href={languageHref("fr")}
              className={cn(
                "transition-colors hover:text-slate-900",
                lang === "fr" ? "text-slate-900" : ""
              )}
            >
              FR
            </Link>
          </div>
        </nav>
      </div>
    </header>
  );
}
