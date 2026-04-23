import json
import logging
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from app.core.config import settings
from app.services.market_data.base_provider import (
    BaseMarketDataProvider,
    MarketCurveData,
    MarketCurvePoint,
    MarketProviderError,
)

logger = logging.getLogger(__name__)


class YahooFinanceProvider(BaseMarketDataProvider):
    provider_name = "yahoo-finance"

    def fetch_curve(self, symbol: str, time_range: str, interval: str) -> MarketCurveData:
        endpoint = f"{settings.yahoo_finance_base_url.rstrip('/')}/v8/finance/chart/{quote(symbol)}"
        params = {"range": time_range, "interval": interval}
        url = f"{endpoint}?{urlencode(params)}"
        request = Request(
            url=url,
            headers={
                "Accept": "application/json",
                "User-Agent": "One90News/1.0",
            },
            method="GET",
        )

        logger.info(
            "event=market_curve_request_started provider=%s symbol=%s range=%s interval=%s",
            self.provider_name,
            symbol,
            time_range,
            interval,
        )

        try:
            with urlopen(request, timeout=settings.yahoo_finance_timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            logger.warning(
                "event=market_curve_http_error provider=%s symbol=%s status=%s",
                self.provider_name,
                symbol,
                error.code,
            )
            raise MarketProviderError(f"Yahoo Finance HTTP error ({error.code}).") from error
        except URLError as error:
            logger.warning(
                "event=market_curve_network_error provider=%s symbol=%s",
                self.provider_name,
                symbol,
            )
            raise MarketProviderError("Yahoo Finance network error.") from error
        except Exception as error:
            logger.exception(
                "event=market_curve_unexpected_error provider=%s symbol=%s",
                self.provider_name,
                symbol,
            )
            raise MarketProviderError("Yahoo Finance unexpected error.") from error

        result = _extract_result(payload)
        points = _build_points(result)
        if len(points) < 2:
            raise MarketProviderError("Yahoo Finance response did not contain enough datapoints.")

        change_percent = _compute_change_percent(points)
        trend = _trend_from_change(change_percent)

        return MarketCurveData(
            symbol=symbol,
            time_range=time_range,
            interval=interval,
            source=self.provider_name,
            points=points,
            change_percent=change_percent,
            trend=trend,
            as_of=datetime.now(timezone.utc),
        )


def _extract_result(payload: dict) -> dict:
    chart = payload.get("chart", {})
    results = chart.get("result") or []
    if not results:
        raise MarketProviderError("Yahoo Finance returned an empty chart result.")
    first = results[0]
    if not isinstance(first, dict):
        raise MarketProviderError("Yahoo Finance chart result payload is invalid.")
    return first


def _build_points(result: dict) -> list[MarketCurvePoint]:
    timestamps = result.get("timestamp") or []
    quote_values = (
        result.get("indicators", {})
        .get("quote", [{}])[0]
        .get("close", [])
    )
    if not timestamps or not quote_values:
        return []

    points: list[MarketCurvePoint] = []
    for raw_ts, raw_close in zip(timestamps, quote_values):
        if raw_ts is None or raw_close is None:
            continue
        try:
            ts = datetime.fromtimestamp(int(raw_ts), tz=timezone.utc)
            close = round(float(raw_close), 4)
        except (TypeError, ValueError):
            continue
        points.append(MarketCurvePoint(timestamp=ts, close=close))
    return points


def _compute_change_percent(points: list[MarketCurvePoint]) -> float:
    first = points[0].close
    last = points[-1].close
    if first == 0:
        return 0.0
    return round(((last - first) / first) * 100.0, 2)


def _trend_from_change(change_percent: float) -> str:
    if change_percent > 0.2:
        return "up"
    if change_percent < -0.2:
        return "down"
    return "flat"
