import Image from "next/image";
import Link from "next/link";
import { cn } from "@/lib/utils";

type BrandLogoProps = {
  compact?: boolean;
  className?: string;
  href?: string;
  showWordmark?: boolean;
};

export default function BrandLogo({
  compact = false,
  className,
  href = "/",
  showWordmark = true
}: BrandLogoProps) {
  const iconSize = compact ? 36 : 104;

  const content = (
    <span className={cn("inline-flex items-center", compact ? "gap-2 sm:gap-3" : "gap-5", className)}>
      <Image
        src={compact ? "/branding/one90news-logo-nav.svg" : "/branding/one90news-logo.svg"}
        alt="One90News logo"
        width={iconSize}
        height={iconSize}
        priority
        className={cn(
          "h-auto w-auto shrink-0",
          compact
            ? "max-h-8 max-w-8 sm:max-h-9 sm:max-w-9 lg:max-h-10 lg:max-w-10"
            : "max-h-[104px] max-w-[104px] sm:max-h-[124px] sm:max-w-[124px]"
        )}
      />

      {showWordmark ? (
        <span
          className={cn(
            "font-display leading-none tracking-tight text-slate-900",
            compact ? "text-[1.05rem] sm:text-[1.35rem] lg:text-[1.65rem]" : "text-[2.85rem] sm:text-[3.25rem]"
          )}
        >
          One90News
        </span>
      ) : null}
    </span>
  );

  if (!href) {
    return content;
  }

  return (
    <Link href={href} aria-label="One90News home" className="inline-flex">
      {content}
    </Link>
  );
}
