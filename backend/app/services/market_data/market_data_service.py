import logging
import math
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.schemas import MarketCurveOut, MarketCurvePointOut
from app.core.text import normalize_text
from app.services.market_data.base_provider import (
    BaseMarketDataProvider,
    MarketCurveData,
    MarketCurvePoint,
    MarketProviderError,
)
from app.services.market_data.stooq_provider import StooqProvider
from app.services.market_data.yahoo_finance_provider import YahooFinanceProvider

logger = logging.getLogger(__name__)

ProviderFactory = Callable[[], BaseMarketDataProvider]

MARKET_PROVIDER_FACTORIES: dict[str, ProviderFactory] = {
    "yahoo": YahooFinanceProvider,
    "yahoo-finance": YahooFinanceProvider,
    "stooq": StooqProvider,
}

ALLOWED_RANGES = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"}
ALLOWED_INTERVALS = {"5m", "1d", "1wk", "1mo"}


class MarketDataService:
    def __init__(self, providers: list[BaseMarketDataProvider] | None = None) -> None:
        self.providers = providers or _build_market_provider_instances()

    def get_market_curve(
        self,
        symbol: str | None = None,
        time_range: str | None = None,
        interval: str | None = None,
    ) -> MarketCurveOut:
        resolved_symbol = (symbol or settings.market_default_symbol).strip() or settings.market_default_symbol
        requested_range = (time_range or settings.market_default_range).strip() or settings.market_default_range
        requested_interval = (interval or settings.market_default_interval).strip() or settings.market_default_interval
        resolved_range = requested_range if requested_range in ALLOWED_RANGES else settings.market_default_range
        resolved_interval = (
            requested_interval
            if requested_interval in ALLOWED_INTERVALS
            else settings.market_default_interval
        )

        for provider in self.providers:
            try:
                curve = provider.fetch_curve(
                    symbol=resolved_symbol,
                    time_range=resolved_range,
                    interval=resolved_interval,
                )
                sorted_points = sorted(curve.points, key=lambda item: item.timestamp)
                curve = MarketCurveData(
                    symbol=curve.symbol,
                    time_range=curve.time_range,
                    interval=curve.interval,
                    source=curve.source,
                    points=sorted_points,
                    change_percent=curve.change_percent,
                    trend=curve.trend,
                    as_of=curve.as_of,
                )
                logger.info(
                    "event=market_curve_fetched provider=%s symbol=%s points=%s change_pct=%.2f",
                    provider.provider_name,
                    resolved_symbol,
                    len(curve.points),
                    curve.change_percent,
                )
                return _serialize_curve(curve)
            except MarketProviderError as error:
                logger.warning(
                    "event=market_curve_provider_failed provider=%s symbol=%s error=%s",
                    provider.provider_name,
                    resolved_symbol,
                    str(error),
                )
            except Exception:
                logger.exception(
                    "event=market_curve_provider_unexpected_failure provider=%s symbol=%s",
                    provider.provider_name,
                    resolved_symbol,
                )

        if settings.market_data_fallback_enabled:
            fallback = _build_fallback_curve(
                symbol=resolved_symbol,
                time_range=resolved_range,
                interval=resolved_interval,
            )
            logger.warning(
                "event=market_curve_fallback_used symbol=%s points=%s",
                resolved_symbol,
                len(fallback.points),
            )
            return _serialize_curve(fallback)

        raise MarketProviderError("Unable to fetch market curve from configured providers.")


def _build_market_provider_instances() -> list[BaseMarketDataProvider]:
    providers: list[BaseMarketDataProvider] = []
    for name in settings.market_data_providers:
        key = normalize_text(name)
        if key == "stooq" and not settings.stooq_api_key:
            logger.info("event=market_provider_skipped provider=%s reason=missing_stooq_api_key", name)
            continue
        factory = MARKET_PROVIDER_FACTORIES.get(key)
        if not factory:
            logger.warning("event=market_provider_unavailable provider=%s", name)
            continue
        providers.append(factory())
    if not providers:
        providers.append(YahooFinanceProvider())
    return providers


def _serialize_curve(curve: MarketCurveData) -> MarketCurveOut:
    return MarketCurveOut(
        symbol=curve.symbol,
        time_range=curve.time_range,
        interval=curve.interval,
        source=curve.source,
        points=[
            MarketCurvePointOut(timestamp=point.timestamp, close=point.close)
            for point in curve.points
        ],
        change_percent=curve.change_percent,
        trend=curve.trend,
        as_of=curve.as_of,
    )


def _build_fallback_curve(symbol: str, time_range: str, interval: str) -> MarketCurveData:
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    points: list[MarketCurvePoint] = []
    base = 100.0

    if time_range == "1d":
        interval_minutes = 5 if interval == "5m" else 60
        points_count = 78 if interval_minutes == 5 else 24
        start = now - timedelta(minutes=interval_minutes * (points_count - 1))
        for idx in range(points_count):
            t = start + timedelta(minutes=interval_minutes * idx)
            seasonal = math.sin(idx / 5.5) * 0.55
            drift = idx * 0.03
            close = round(base + drift + seasonal, 4)
            points.append(MarketCurvePoint(timestamp=t, close=close))
    else:
        for idx in range(30):
            t = now - timedelta(days=29 - idx)
            seasonal = math.sin(idx / 4.0) * 1.4
            drift = idx * 0.18
            close = round(base + drift + seasonal, 4)
            points.append(MarketCurvePoint(timestamp=t, close=close))

    first = points[0].close
    last = points[-1].close
    change_percent = round(((last - first) / first) * 100.0, 2) if first else 0.0
    trend = "up" if change_percent >= 0 else "down"

    return MarketCurveData(
        symbol=symbol,
        time_range=time_range,
        interval=interval,
        source="fallback-synthetic",
        points=points,
        change_percent=change_percent,
        trend=trend,
        as_of=now,
    )
