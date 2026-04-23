import logging
from collections.abc import Callable

from app.core.config import settings
from app.core.text import normalize_text
from app.providers.base_provider import BaseProvider
from app.providers.mock_provider import MockProvider
from app.providers.newsapi_provider import NewsAPIProvider

logger = logging.getLogger(__name__)

ProviderFactory = Callable[[], BaseProvider]

PROVIDER_FACTORIES: dict[str, ProviderFactory] = {
    "mock": MockProvider,
    "newsapi": NewsAPIProvider,
}


def build_provider_instances(provider_names: list[str] | None = None) -> list[BaseProvider]:
    resolved_names = provider_names or settings.ingestion_providers
    providers: list[BaseProvider] = []

    for name in resolved_names:
        key = normalize_text(name)
        if key == "newsapi" and not settings.news_api_key:
            logger.info(
                "event=provider_skipped provider=%s reason=missing_news_api_key",
                name,
            )
            continue
        factory = PROVIDER_FACTORIES.get(key)
        if not factory:
            logger.warning("event=provider_unavailable provider=%s", name)
            continue
        providers.append(factory())

    return providers
