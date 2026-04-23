import { cn } from "@/lib/utils";
import { ACTIVE_LOGO_VARIANT, type LogoVariant } from "@/lib/logoVariants";

type LogoProps = {
  className?: string;
  compact?: boolean;
  variant?: LogoVariant;
};

function OrbitGridMark() {
  return (
    <svg aria-hidden="true" viewBox="0 0 48 48" className="h-full w-full">
      <g fill="none" strokeLinecap="round">
        <circle cx="24" cy="24" r="17.5" stroke="var(--accent-primary)" strokeWidth="3.2" />
        <path d="M9.2 24A14.8 14.8 0 0 1 24 9.2" stroke="var(--accent-electric)" strokeWidth="3" />
        <path d="M13.3 24A10.7 10.7 0 0 1 24 13.3" stroke="var(--accent-mid)" strokeWidth="2.8" />
        <path d="M23.5 16.2L19.4 6.8" stroke="var(--accent-primary)" strokeWidth="3.2" />
      </g>

      <circle cx="24" cy="24" r="6.6" fill="var(--accent-deep)" />
      <circle cx="8.9" cy="31.8" r="3.1" fill="var(--accent-primary)" />
      <circle cx="36.8" cy="11.2" r="2.9" fill="var(--accent-electric)" />
      <circle cx="29.9" cy="38.3" r="2.4" fill="var(--accent-cyan)" />
    </svg>
  );
}

function SignalPulseMark() {
  return (
    <svg aria-hidden="true" viewBox="0 0 48 48" className="h-full w-full">
      <g fill="none" strokeLinecap="round">
        <path d="M7 24C7 14.6 14.6 7 24 7" stroke="var(--accent-primary)" strokeWidth="3.4" />
        <path d="M12 24C12 17.3 17.3 12 24 12" stroke="var(--accent-electric)" strokeWidth="3" />
        <path d="M17 24C17 20 20 17 24 17" stroke="var(--accent-mid)" strokeWidth="2.8" />
      </g>
      <circle cx="24" cy="24" r="6.4" fill="var(--accent-deep)" />
      <circle cx="34.8" cy="13.4" r="2.8" fill="var(--accent-primary)" />
      <circle cx="13" cy="35" r="2.8" fill="var(--accent-electric)" />
    </svg>
  );
}

function CoreAxisMark() {
  return (
    <svg aria-hidden="true" viewBox="0 0 48 48" className="h-full w-full">
      <circle cx="24" cy="24" r="17" fill="none" stroke="var(--accent-electric)" strokeWidth="2.8" />
      <circle cx="24" cy="24" r="11.4" fill="none" stroke="var(--accent-primary)" strokeWidth="2.8" />
      <circle cx="24" cy="24" r="5.8" fill="none" stroke="var(--accent-mid)" strokeWidth="2.8" />
      <circle cx="24" cy="24" r="2.8" fill="var(--accent-deep)" />
      <circle cx="36.5" cy="11.6" r="2.6" fill="var(--accent-primary)" />
    </svg>
  );
}

function getLogoMark(variant: LogoVariant) {
  if (variant === "signalPulse") {
    return <SignalPulseMark />;
  }
  if (variant === "coreAxis") {
    return <CoreAxisMark />;
  }
  return <OrbitGridMark />;
}

export default function Logo({ className, compact = false, variant = ACTIVE_LOGO_VARIANT }: LogoProps) {
  return (
    <div className={cn("inline-flex items-center gap-3", className)} aria-label="ONE90NEWS">
      <div className={cn(compact ? "h-9 w-9" : "h-12 w-12")}>{getLogoMark(variant)}</div>
      <span
        className={cn(
          "font-display font-bold uppercase text-[var(--accent-deep)]",
          compact ? "text-[20px] tracking-[0.03em]" : "text-[30px] tracking-[0.04em]"
        )}
      >
        ONE<span className="text-[var(--accent-primary)]">90</span>NEWS
      </span>
    </div>
  );
}

