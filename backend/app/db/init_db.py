from sqlalchemy import inspect
from sqlmodel import SQLModel, Session

from app.core.config import settings
from app.db.seed import seed_database
from app.db.session import engine
from app.models import (  # noqa: F401
    Article,
    ArticleCluster,
    AlertEvent,
    ClusterContradictionScore,
    ClusterImpactScore,
    Company,
    CompanyRiskSnapshot,
    CredibilityScore,
    EventClusterHistory,
    Query,
    Source,
    Watchlist,
    WatchlistItem,
)


def initialize_database() -> None:
    SQLModel.metadata.create_all(engine)
    _apply_sqlite_migrations()
    if settings.seed_on_startup:
        with Session(engine) as session:
            seed_database(session)


def _apply_sqlite_migrations() -> None:
    if engine.dialect.name != "sqlite":
        return

    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    if "articles" not in table_names:
        return

    existing_columns = {column["name"] for column in inspector.get_columns("articles")}
    with engine.begin() as connection:
        if "normalized_text" not in existing_columns:
            connection.exec_driver_sql(
                "ALTER TABLE articles ADD COLUMN normalized_text TEXT DEFAULT ''"
            )
