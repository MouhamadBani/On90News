const PLACEHOLDER_HOST_MARKERS = ["example.", "localhost", "127.0.0.1"];

type ResolveArticleUrlInput = {
  rawUrl: string;
  title?: string;
  sourceName?: string;
  sourceDomain?: string | null;
};

function normalizeHttpUrl(value: string | null | undefined): string | null {
  const raw = (value ?? "").trim();
  if (!raw) {
    return null;
  }
  if (/^https?:\/\//i.test(raw)) {
    return raw;
  }
  if (/^www\./i.test(raw)) {
    return `https://${raw}`;
  }
  if (/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(raw)) {
    return `https://${raw}`;
  }
  return null;
}

function isPlaceholderHost(hostname: string): boolean {
  const lowered = hostname.toLowerCase();
  return PLACEHOLDER_HOST_MARKERS.some((marker) => lowered.includes(marker));
}

function buildFallbackUrl(sourceDomain?: string | null, sourceName?: string, title?: string): string {
  const normalizedDomain = normalizeHttpUrl(sourceDomain ?? undefined);
  if (normalizedDomain) {
    return normalizedDomain;
  }

  const query = [sourceName, title].filter(Boolean).join(" ").trim();
  if (query) {
    return `https://news.google.com/search?q=${encodeURIComponent(query)}`;
  }

  return "https://news.google.com";
}

export function resolveArticleUrl({
  rawUrl,
  title,
  sourceName,
  sourceDomain
}: ResolveArticleUrlInput): string {
  const normalizedUrl = normalizeHttpUrl(rawUrl);
  if (!normalizedUrl) {
    return buildFallbackUrl(sourceDomain, sourceName, title);
  }

  try {
    const parsed = new URL(normalizedUrl);
    if (isPlaceholderHost(parsed.hostname)) {
      return buildFallbackUrl(sourceDomain, sourceName, title);
    }
    return parsed.toString();
  } catch {
    return buildFallbackUrl(sourceDomain, sourceName, title);
  }
}
