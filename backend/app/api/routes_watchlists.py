import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.core.schemas import (
    AlertListResponse,
    AlertOut,
    WatchlistAddItemRequest,
    WatchlistCreateRequest,
    WatchlistItemOut,
    WatchlistListResponse,
    WatchlistOut,
)
from app.db.session import get_session
from app.services.intelligence import (
    add_watchlist_item,
    create_watchlist,
    get_watchlist,
    list_alerts,
    list_watchlist_items,
    list_watchlists,
)

router = APIRouter(tags=["watchlists"])


@router.get("/watchlists", response_model=WatchlistListResponse)
def get_watchlists(
    owner_key: str | None = Query(default=None, max_length=120),
    include_inactive: bool = Query(default=False),
    session: Session = Depends(get_session),
) -> WatchlistListResponse:
    watchlists = list_watchlists(
        session=session,
        owner_key=owner_key,
        include_inactive=include_inactive,
    )
    results = []
    for watchlist in watchlists:
        if watchlist.id is None:
            continue
        items = list_watchlist_items(
            session=session,
            watchlist_id=watchlist.id,
            include_inactive=include_inactive,
        )
        results.append(
            WatchlistOut(
                id=watchlist.id,
                name=watchlist.name,
                owner_key=watchlist.owner_key,
                is_active=watchlist.is_active,
                created_at=watchlist.created_at,
                items=[
                    WatchlistItemOut(
                        id=item.id or 0,
                        entity_type=item.entity_type,
                        entity_value=item.entity_value,
                        is_active=item.is_active,
                        created_at=item.created_at,
                    )
                    for item in items
                ],
            )
        )

    return WatchlistListResponse(
        total_results=len(results),
        results=results,
    )


@router.post("/watchlists", response_model=WatchlistOut)
def post_watchlist(
    payload: WatchlistCreateRequest,
    session: Session = Depends(get_session),
) -> WatchlistOut:
    watchlist = create_watchlist(
        session=session,
        name=payload.name,
        owner_key=payload.owner_key,
    )
    session.commit()
    session.refresh(watchlist)
    return WatchlistOut(
        id=watchlist.id or 0,
        name=watchlist.name,
        owner_key=watchlist.owner_key,
        is_active=watchlist.is_active,
        created_at=watchlist.created_at,
        items=[],
    )


@router.post("/watchlists/{watchlist_id}/items", response_model=WatchlistItemOut)
def post_watchlist_item(
    watchlist_id: int,
    payload: WatchlistAddItemRequest,
    session: Session = Depends(get_session),
) -> WatchlistItemOut:
    watchlist = get_watchlist(session=session, watchlist_id=watchlist_id)
    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    item = add_watchlist_item(
        session=session,
        watchlist_id=watchlist_id,
        entity_type=payload.entity_type,
        entity_value=payload.entity_value,
    )
    session.commit()
    session.refresh(item)
    return WatchlistItemOut(
        id=item.id or 0,
        entity_type=item.entity_type,
        entity_value=item.entity_value,
        is_active=item.is_active,
        created_at=item.created_at,
    )


@router.get("/watchlists/{watchlist_id}/alerts", response_model=AlertListResponse)
def get_watchlist_alerts(
    watchlist_id: int,
    limit: int = Query(default=100, ge=1, le=300),
    unread_only: bool = Query(default=False),
    session: Session = Depends(get_session),
) -> AlertListResponse:
    watchlist = get_watchlist(session=session, watchlist_id=watchlist_id)
    if not watchlist:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    alerts = list_alerts(
        session=session,
        watchlist_id=watchlist_id,
        limit=limit,
        unread_only=unread_only,
    )
    return AlertListResponse(
        total_results=len(alerts),
        results=[_serialize_alert(alert) for alert in alerts],
    )


@router.get("/alerts", response_model=AlertListResponse)
def get_all_alerts(
    limit: int = Query(default=100, ge=1, le=300),
    unread_only: bool = Query(default=False),
    session: Session = Depends(get_session),
) -> AlertListResponse:
    alerts = list_alerts(
        session=session,
        watchlist_id=None,
        limit=limit,
        unread_only=unread_only,
    )
    return AlertListResponse(
        total_results=len(alerts),
        results=[_serialize_alert(alert) for alert in alerts],
    )


def _serialize_alert(alert) -> AlertOut:
    payload = None
    if alert.payload_json:
        try:
            payload = json.loads(alert.payload_json)
        except json.JSONDecodeError:
            payload = None
    return AlertOut(
        id=alert.id or 0,
        watchlist_id=alert.watchlist_id,
        company_id=alert.company_id,
        cluster_id=alert.cluster_id,
        alert_type=alert.alert_type,
        severity=alert.severity,
        title=alert.title,
        message=alert.message,
        payload=payload,
        triggered_at=alert.triggered_at,
        is_read=alert.is_read,
    )

