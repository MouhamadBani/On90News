from sqlmodel import Session, select

from app.core.text import normalize_text
from app.models import Watchlist, WatchlistItem


def create_watchlist(
    session: Session,
    *,
    name: str,
    owner_key: str | None = None,
) -> Watchlist:
    watchlist = Watchlist(
        name=name.strip(),
        normalized_name=normalize_text(name),
        owner_key=owner_key.strip() if owner_key else None,
        is_active=True,
    )
    session.add(watchlist)
    session.flush()
    return watchlist


def list_watchlists(
    session: Session,
    *,
    owner_key: str | None = None,
    include_inactive: bool = False,
) -> list[Watchlist]:
    statement = select(Watchlist)
    if owner_key:
        statement = statement.where(Watchlist.owner_key == owner_key)
    if not include_inactive:
        statement = statement.where(Watchlist.is_active.is_(True))
    return session.exec(statement.order_by(Watchlist.name.asc())).all()


def get_watchlist(session: Session, watchlist_id: int) -> Watchlist | None:
    return session.exec(
        select(Watchlist).where(Watchlist.id == watchlist_id)
    ).first()


def add_watchlist_item(
    session: Session,
    *,
    watchlist_id: int,
    entity_type: str,
    entity_value: str,
) -> WatchlistItem:
    normalized_entity_value = normalize_text(entity_value)
    existing = session.exec(
        select(WatchlistItem).where(
            WatchlistItem.watchlist_id == watchlist_id,
            WatchlistItem.entity_type == entity_type,
            WatchlistItem.normalized_entity_value == normalized_entity_value,
        )
    ).first()
    if existing:
        if not existing.is_active:
            existing.is_active = True
        return existing

    item = WatchlistItem(
        watchlist_id=watchlist_id,
        entity_type=entity_type,
        entity_value=entity_value.strip(),
        normalized_entity_value=normalized_entity_value,
        is_active=True,
    )
    session.add(item)
    session.flush()
    return item


def list_watchlist_items(
    session: Session,
    *,
    watchlist_id: int,
    include_inactive: bool = False,
) -> list[WatchlistItem]:
    statement = select(WatchlistItem).where(WatchlistItem.watchlist_id == watchlist_id)
    if not include_inactive:
        statement = statement.where(WatchlistItem.is_active.is_(True))
    return session.exec(statement.order_by(WatchlistItem.entity_type.asc(), WatchlistItem.entity_value.asc())).all()

