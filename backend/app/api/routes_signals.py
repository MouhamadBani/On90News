from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.core.language import normalize_language
from app.core.schemas import LiveSignalsResponse
from app.db.session import get_session
from app.services.signals_service import get_live_signals

router = APIRouter(tags=["signals"])


@router.get("/signals", response_model=LiveSignalsResponse)
def list_live_signals(
    limit: int = Query(default=24, ge=1, le=80),
    refresh: bool = Query(default=True),
    force_refresh: bool = Query(default=False),
    lang: Literal["en", "fr"] = Query(default="en"),
    session: Session = Depends(get_session),
) -> LiveSignalsResponse:
    return get_live_signals(
        session=session,
        limit=limit,
        refresh=refresh,
        force_refresh=force_refresh,
        language=normalize_language(lang),
    )
