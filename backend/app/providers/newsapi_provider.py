import json
import logging
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.core.config import settings
from app.providers.base_provider import (
    BaseProvider,
    NormalizedProviderArticle,
    ProviderConfigurationError,
    ProviderFetchError,
    ProviderRateLimitError,
)

logger = logging.getLogger(__name__)


class NewsAPIProvider(BaseProvider):
    provider_name = "newsapi"

    def fetch_articles(self, query: str) -> list[dict[str, Any]]:
        if not settings.news_api_key:
            raise ProviderConfigurationError(
                "NEWS_API_KEY is not configured but NewsAPI provider is enabled."
            )

        page_size = min(max(settings.news_api_page_size, 1), 100)
        params = {
            "q": query,
            "language": settings.news_api_language,
            "sortBy": "publishedAt",
            "pageSize": str(page_size),
        }
        endpoint = f"{settings.news_api_base_url.rstrip('/')}/v2/everything"
        url = f"{endpoint}?{urlencode(params)}"
        request = Request(
            url=url,
            headers={
                "X-Api-Key": settings.news_api_key,
                "Accept": "application/json",
                "User-Agent": "One90News/1.0",
            },
            method="GET",
        )

        logger.info(
            "event=newsapi_request_started provider=%s query=%s endpoint=%s page_size=%s",
            self.provider_name,
            query,
            endpoint,
            page_size,
        )

        try:
            with urlopen(request, timeout=settings.news_api_timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code == 429:
                logger.warning(
                    "event=newsapi_rate_limited provider=%s query=%s status=%s",
                    self.provider_name,
                    query,
                    error.code,
                )
                raise ProviderRateLimitError("NewsAPI rate limit reached.") from error
            logger.exception(
                "event=newsapi_http_error provider=%s query=%s status=%s",
                self.provider_name,
                query,
                error.code,
            )
            raise ProviderFetchError(f"NewsAPI HTTP error: {error.code}") from error
        except URLError as error:
            logger.exception(
                "event=newsapi_network_error provider=%s query=%s",
                self.provider_name,
                query,
            )
            raise ProviderFetchError("NewsAPI network error.") from error
        except Exception as error:
            logger.exception(
                "event=newsapi_unexpected_error provider=%s query=%s",
                self.provider_name,
                query,
            )
            raise ProviderFetchError("NewsAPI unexpected error.") from error

        status = payload.get("status")
        if status != "ok":
            code = str(payload.get("code", ""))
            message = payload.get("message", "NewsAPI returned a non-ok status.")
            if code.lower() in {"ratelimited", "toomanyrequests"}:
                logger.warning(
                    "event=newsapi_rate_limited provider=%s query=%s code=%s",
                    self.provider_name,
                    query,
                    code,
                )
                raise ProviderRateLimitError(message)
            logger.error(
                "event=newsapi_response_error provider=%s query=%s code=%s message=%s",
                self.provider_name,
                query,
                code,
                message,
            )
            raise ProviderFetchError(message)

        articles = payload.get("articles", [])
        if not isinstance(articles, list):
            raise ProviderFetchError("NewsAPI response did not contain a valid articles list.")

        logger.info(
            "event=newsapi_request_completed provider=%s query=%s fetched=%s",
            self.provider_name,
            query,
            len(articles),
        )
        return articles

    def normalize(self, article: dict[str, Any]) -> NormalizedProviderArticle:
        source_raw = article.get("source")
        source_obj = source_raw if isinstance(source_raw, dict) else {}
        source_name = (
            str(source_obj.get("name", "")).strip()
            or str(source_raw).strip()
            or "Unknown Source"
        )

        published_at_raw = str(article.get("publishedAt", "")).strip()
        published_at = _parse_newsapi_datetime(published_at_raw)

        title = str(article.get("title", "")).strip()
        summary = str(article.get("description", "")).strip() or None
        content = str(article.get("content", "")).strip() or None
        url = str(article.get("url", "")).strip()

        if not summary and content:
            summary = content

        return NormalizedProviderArticle(
            title=title,
            content=content,
            summary=summary,
            source=source_name,
            published_at=published_at,
            url=url,
            company=None,
            raw_metadata={
                "provider": self.provider_name,
                "author": article.get("author"),
                "source_id": source_obj.get("id"),
                "source_name": source_name,
                "image_url": article.get("urlToImage"),
                "newsapi_published_at": published_at_raw,
            },
        )


def _parse_newsapi_datetime(value: str) -> datetime:
    if not value:
        return datetime.now(timezone.utc)

    parsed_value = value
    if parsed_value.endswith("Z"):
        parsed_value = parsed_value.replace("Z", "+00:00")

    try:
        parsed = datetime.fromisoformat(parsed_value)
    except ValueError:
        return datetime.now(timezone.utc)

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)
