export type BrandVariant = "minimal" | "bold" | "premium" | "creative";
export type BrandAsset = "logo" | "wordmark" | "mark" | "icon";

export const ACTIVE_BRAND_VARIANT: BrandVariant = "creative";

export function brandAssetPath(
  asset: BrandAsset,
  variant: BrandVariant = ACTIVE_BRAND_VARIANT
): string {
  return `/brand/${variant}/${asset}.svg`;
}
