from collections.abc import Generator

from sqlmodel import Session, create_engine

from app.core.config import settings


def _normalize_database_url(raw_url: str) -> str:
    candidate = raw_url.strip()
    if candidate.startswith("postgres://"):
        return candidate.replace("postgres://", "postgresql+psycopg://", 1)
    if candidate.startswith("postgresql://") and "+psycopg" not in candidate:
        return candidate.replace("postgresql://", "postgresql+psycopg://", 1)
    return candidate


database_url = _normalize_database_url(settings.database_url)
is_sqlite = database_url.startswith("sqlite")

engine_kwargs: dict = {"echo": False}
if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs.update(
        {
            "pool_pre_ping": settings.db_pool_pre_ping,
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_max_overflow,
            "pool_recycle": settings.db_pool_recycle_seconds,
        }
    )

engine = create_engine(database_url, **engine_kwargs)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
