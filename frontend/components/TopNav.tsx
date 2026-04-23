"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";

import { brandAssetPath } from "@/lib/branding";

const NAV_ITEMS = [
  { href: "/", label: "Search" },
  { href: "/results", label: "Results" }
];

function isActivePath(pathname: string, href: string): boolean {
  if (href === "/") {
    return pathname === "/";
  }
  return pathname.startsWith(href);
}

export default function TopNav() {
  const pathname = usePathname();

  return (
    <header className="top-nav">
      <div className="top-nav-inner">
        <Link href="/" className="top-nav-brand" aria-label="Go to search home">
          <Image
            className="top-nav-wordmark"
            src={brandAssetPath("logo")}
            alt="ONE90NEWS"
            width={680}
            height={132}
            priority
          />
        </Link>

        <nav className="top-nav-links" aria-label="Primary navigation">
          {NAV_ITEMS.map((item) => {
            const active = isActivePath(pathname, item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`top-nav-link ${active ? "is-active" : ""}`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
