import csv
import logging
from datetime import datetime, timedelta, timezone
from io import StringIO
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from app.core.config import settings
from app.services.market_data.base_provider import (
    BaseMarketDataProvider,
    MarketCurveData,
    MarketCurvePoint,
    MarketProviderError,
)

logger = logging.getLogger(__name__)

SUPPORTED_INTERVALS = {"1d", "5m"}
RANGE_TO_DAYS: dict[str, int] = {
    "1d": 2,
    "5d": 5,
    "1mo": 31,
    "3mo": 92,
    "6mo": 183,
    "1y": 366,
    "2y": 732,
    "5y": 1826,
    "10y": 3653,
    "ytd": 366,
    "max": 20000,
}


class StooqProvider(BaseMarketDataProvider):
    provider_name = "stooq"

    def fetch_curve(self, symbol: str, time_range: str, interval: str) -> MarketCurveData:
        if interval not in SUPPORTED_INTERVALS:
            raise MarketProviderError(
                f"Stooq supports daily-derived intervals only (received interval={interval})."
            )
        if not settings.stooq_api_key:
            raise MarketProviderError("Stooq API key is not configured.")

        stooq_symbol = _to_stooq_symbol(symbol=symbol)
        endpoint = (
            f"{settings.stooq_base_url.rstrip('/')}/q/d/l/"
            f"?s={quote(stooq_symbol)}&i=d&apikey={quote(settings.stooq_api_key)}"
        )
        request = Request(
            url=endpoint,
            headers={
                "Accept": "text/csv",
                "User-Agent": "One90News/1.0",
            },
            method="GET",
        )

        logger.info(
            "event=market_curve_request_started provider=%s symbol=%s stooq_symbol=%s range=%s interval=%s",
            self.provider_name,
            symbol,
            stooq_symbol,
            time_range,
            interval,
        )

        try:
            with urlopen(request, timeout=settings.stooq_timeout_seconds) as response:
                body = response.read().decode("utf-8", errors="replace")
        except HTTPError as error:
            logger.warning(
                "event=market_curve_http_error provider=%s symbol=%s status=%s",
                self.provider_name,
                symbol,
                error.code,
            )
            raise MarketProviderError(f"Stooq HTTP error ({error.code}).") from error
        except URLError as error:
            logger.warning(
                "event=market_curve_network_error provider=%s symbol=%s",
                self.provider_name,
                symbol,
            )
            raise MarketProviderError("Stooq network error.") from error
        except Exception as error:
            logger.exception(
                "event=market_curve_unexpected_error provider=%s symbol=%s",
                self.provider_name,
                symbol,
            )
            raise MarketProviderError("Stooq unexpected error.") from error

        if "Get your apikey" in body:
            raise MarketProviderError("Stooq API key is invalid or unauthorized.")

        points = _parse_stooq_csv(body=body, time_range=time_range)
        if len(points) < 2:
            raise MarketProviderError("Stooq response did not contain enough datapoints.")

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


def _to_stooq_symbol(symbol: str) -> str:
    cleaned = symbol.strip()
    upper = cleaned.upper()

    aliases = {
        "^GSPC": "^SPX",
        "^DJI": "^DJI",
        "^IXIC": "^NDQ",
        "^RUT": "^RUT",
    }
    mapped = aliases.get(upper, upper)

    if mapped.startswith("^"):
        return mapped.lower()

    if "." in mapped:
        return mapped.lower()
    return f"{mapped.lower()}.us"


def _parse_stooq_csv(body: str, time_range: str) -> list[MarketCurvePoint]:
    reader = csv.DictReader(StringIO(body))
    rows: list[MarketCurvePoint] = []
    for row in reader:
        raw_date = (row.get("Date") or "").strip()
        raw_close = (row.get("Close") or "").strip()
        if not raw_date or not raw_close or raw_close.lower() in {"nan", "null"}:
            continue

        try:
            day = datetime.strptime(raw_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            close = round(float(raw_close), 4)
        except (ValueError, TypeError):
            continue
        rows.append(MarketCurvePoint(timestamp=day, close=close))

    rows.sort(key=lambda item: item.timestamp)
    if not rows:
        return rows

    days = RANGE_TO_DAYS.get(time_range, RANGE_TO_DAYS["1mo"])
    if time_range == "max":
        return rows

    cutoff = rows[-1].timestamp - timedelta(days=days)
    return [row for row in rows if row.timestamp >= cutoff]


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
