export type LogoVariant = "orbitGrid" | "signalPulse" | "coreAxis";

export const ACTIVE_LOGO_VARIANT: LogoVariant = "orbitGrid";

export const LOGO_VARIANT_LABELS: Record<LogoVariant, string> = {
  orbitGrid: "Orbit Grid",
  signalPulse: "Signal Pulse",
  coreAxis: "Core Axis"
};

export function logoIconPath(variant: LogoVariant = ACTIVE_LOGO_VARIANT): string {
  return `/logos/${variant}/icon.svg`;
}
