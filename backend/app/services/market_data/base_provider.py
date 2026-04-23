from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class MarketCurvePoint:
    timestamp: datetime
    close: float


@dataclass(frozen=True)
class MarketCurveData:
    symbol: str
    time_range: str
    interval: str
    source: str
    points: list[MarketCurvePoint]
    change_percent: float
    trend: str
    as_of: datetime


class MarketDataError(Exception):
    """Base market data error."""


class MarketProviderError(MarketDataError):
    """Raised when provider fetch or parse fails."""


class BaseMarketDataProvider(ABC):
    provider_name: str = "base-market-provider"

    @abstractmethod
    def fetch_curve(self, symbol: str, time_range: str, interval: str) -> MarketCurveData:
        """
        Fetch historical market curve for a symbol and normalize into MarketCurveData.
        """
