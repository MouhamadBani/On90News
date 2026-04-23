from fastapi import APIRouter, HTTPException, Query

from app.core.config import settings
from app.core.schemas import MarketCurveOut
from app.services.market_data import MarketDataService, MarketProviderError

router = APIRouter(tags=["market"])


@router.get("/market/curve", response_model=MarketCurveOut)
def get_market_curve(
    symbol: str = Query(default=settings.market_default_symbol, max_length=24),
    time_range: str = Query(default=settings.market_default_range, alias="range", max_length=24),
    interval: str = Query(default=settings.market_default_interval, max_length=24),
) -> MarketCurveOut:
    service = MarketDataService()
    try:
        return service.get_market_curve(
            symbol=symbol,
            time_range=time_range,
            interval=interval,
        )
    except MarketProviderError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
