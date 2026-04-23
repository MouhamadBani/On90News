import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_articles import router as articles_router
from app.api.routes_briefing import router as briefing_router
from app.api.routes_clusters import router as clusters_router
from app.api.routes_companies import router as companies_router
from app.api.routes_health import router as health_router
from app.api.routes_market import router as market_router
from app.api.routes_risk import router as risk_router
from app.api.routes_search import router as search_router
from app.api.routes_signals import router as signals_router
from app.api.routes_sources import router as sources_router
from app.api.routes_watchlists import router as watchlists_router
from app.core.config import settings
from app.db.init_db import initialize_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Structured company intelligence and credibility scoring API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(search_router)
app.include_router(signals_router)
app.include_router(market_router)
app.include_router(briefing_router)
app.include_router(sources_router)
app.include_router(articles_router)
app.include_router(companies_router)
app.include_router(clusters_router)
app.include_router(risk_router)
app.include_router(watchlists_router)
