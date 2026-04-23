from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from app.core.text import normalize_text


class NormalizedProviderArticle(BaseModel):
    title: str
    content: str | None = None
    summary: str | None = None
    source: str
    published_at: datetime
    url: str
    company: str | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def normalized_text(self) -> str:
        content = self.content or self.summary or ""
        return normalize_text(f"{self.title} {content}".strip())

    @property
    def published_at_utc(self) -> datetime:
        published = self.published_at
        if published.tzinfo is None:
            published = published.replace(tzinfo=timezone.utc)
        return published.astimezone(timezone.utc).replace(microsecond=0)


class ProviderError(Exception):
    """Base provider exception."""


class ProviderConfigurationError(ProviderError):
    """Raised when provider is enabled but not configured correctly."""


class ProviderFetchError(ProviderError):
    """Raised when provider fetch failed."""


class ProviderRateLimitError(ProviderFetchError):
    """Raised when provider rate limiting is encountered."""


class BaseProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    def fetch_articles(self, query: str) -> list[dict[str, Any]]:
        """
        Fetch provider-native article payloads.
        """

    @abstractmethod
    def normalize(self, article: dict[str, Any]) -> NormalizedProviderArticle:
        """
        Convert provider-native payload to the One90News normalized schema.
        """
