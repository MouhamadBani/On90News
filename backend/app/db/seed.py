from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.core.source_registry import SOURCE_REGISTRY
from app.core.text import normalize_text
from app.db.company_universe import GLOBAL_COMPANY_UNIVERSE
from app.models import Article, ArticleCluster, Company, Source
from app.models.base import utc_now

COMPANY_SEED = [
    {"name": "Apple", "ticker": "AAPL"},
    {"name": "Tesla", "ticker": "TSLA"},
    {"name": "Microsoft", "ticker": "MSFT"},
    {"name": "NVIDIA", "ticker": "NVDA"},
]

COMPANY_UNIVERSE_SEED = COMPANY_SEED + GLOBAL_COMPANY_UNIVERSE

ARTICLE_SEED = [
    {
        "title": "Apple raises full-year guidance after stronger iPhone demand",
        "summary": "Management signaled stronger services growth and improved gross margin.",
        "url": "https://example.local/reuters/apple-guidance",
        "source": "Reuters",
        "company": "Apple",
        "cluster": "Quarterly Earnings and Guidance",
        "days_ago": 1,
    },
    {
        "title": "Bloomberg: Apple projects upside to prior revenue outlook",
        "summary": "Supply normalization and pricing resilience were cited as key drivers.",
        "url": "https://example.local/bloomberg/apple-outlook",
        "source": "Bloomberg",
        "company": "Apple",
        "cluster": "Quarterly Earnings and Guidance",
        "days_ago": 1,
    },
    {
        "title": "CNBC reports Apple revises guidance upward in investor call",
        "summary": "Analysts highlighted services momentum and regional demand stability.",
        "url": "https://example.local/cnbc/apple-call",
        "source": "CNBC",
        "company": "Apple",
        "cluster": "Quarterly Earnings and Guidance",
        "days_ago": 2,
    },
    {
        "title": "SEC filing details Apple guidance revision and risk factors",
        "summary": "The filing includes revised assumptions and forward-looking disclosures.",
        "url": "https://example.local/sec/apple-8k",
        "source": "SEC",
        "company": "Apple",
        "cluster": "Regulatory and Compliance Filings",
        "days_ago": 1,
    },
    {
        "title": "WSJ says Tesla board reviews launch timing for lower-cost EV platform",
        "summary": "Program timing was discussed alongside margin and capacity objectives.",
        "url": "https://example.local/wsj/tesla-platform",
        "source": "WSJ",
        "company": "Tesla",
        "cluster": "Leadership and Strategic Moves",
        "days_ago": 3,
    },
    {
        "title": "Forbes notes mixed analyst reaction to Tesla margin trajectory",
        "summary": "Demand elasticity remains favorable, but pricing pressure persists.",
        "url": "https://example.local/forbes/tesla-margin",
        "source": "Forbes",
        "company": "Tesla",
        "cluster": "Quarterly Earnings and Guidance",
        "days_ago": 4,
    },
    {
        "title": "Financial Times: Microsoft signs AI infrastructure pact with EU operators",
        "summary": "The agreement expands capacity and addresses sovereignty requirements.",
        "url": "https://example.local/ft/microsoft-ai-pact",
        "source": "Financial Times",
        "company": "Microsoft",
        "cluster": "Leadership and Strategic Moves",
        "days_ago": 2,
    },
    {
        "title": "Reuters reports NVIDIA secures multiyear data center supply commitments",
        "summary": "Large cloud customers are prioritizing long-term GPU capacity allocation.",
        "url": "https://example.local/reuters/nvda-supply",
        "source": "Reuters",
        "company": "NVIDIA",
        "cluster": "Leadership and Strategic Moves",
        "days_ago": 5,
    },
    {
        "title": "Bloomberg: NVIDIA customer commitments support visibility into next cycle",
        "summary": "Order flow suggests more stable procurement across hyperscaler accounts.",
        "url": "https://example.local/bloomberg/nvda-visibility",
        "source": "Bloomberg",
        "company": "NVIDIA",
        "cluster": "Leadership and Strategic Moves",
        "days_ago": 5,
    },
]


def _seed_sources(session: Session) -> None:
    existing = {
        source.normalized_name: source
        for source in session.exec(select(Source)).all()
    }

    for entry in SOURCE_REGISTRY:
        key = normalize_text(entry.name)
        if key in existing:
            continue
        session.add(
            Source(
                name=entry.name,
                normalized_name=key,
                domain=entry.domain,
                tier=entry.tier,
                is_official=entry.is_official,
            )
        )
    session.commit()


def _seed_companies(session: Session) -> None:
    existing = {
        company.normalized_name: company
        for company in session.exec(select(Company)).all()
    }

    for entry in COMPANY_UNIVERSE_SEED:
        key = normalize_text(entry["name"])
        if key in existing:
            continue
        company = Company(
            name=entry["name"],
            normalized_name=key,
            ticker=entry["ticker"],
        )
        session.add(company)
        existing[key] = company
    session.commit()


def _seed_articles(session: Session) -> None:
    source_map = {
        source.normalized_name: source for source in session.exec(select(Source)).all()
    }
    company_map = {
        company.normalized_name: company for company in session.exec(select(Company)).all()
    }
    cluster_map = {
        cluster.normalized_topic: cluster for cluster in session.exec(select(ArticleCluster)).all()
    }
    existing_urls = {article.url for article in session.exec(select(Article)).all()}

    now = datetime.now(timezone.utc)
    for entry in ARTICLE_SEED:
        if entry["url"] in existing_urls:
            continue

        source = source_map[normalize_text(entry["source"])]
        company = company_map[normalize_text(entry["company"])]
        cluster_key = _build_seed_cluster_key(
            company_name=entry["company"],
            cluster_topic=entry["cluster"],
        )
        cluster = cluster_map.get(cluster_key)
        if not cluster:
            cluster_topic = f"{entry['company']}: {entry['cluster']}"
            cluster = ArticleCluster(
                topic=cluster_topic,
                normalized_topic=cluster_key,
                summary=entry["summary"],
            )
            session.add(cluster)
            session.flush()
            cluster_map[cluster_key] = cluster
        published_at = now - timedelta(days=entry["days_ago"])

        session.add(
            Article(
                title=entry["title"],
                normalized_title=normalize_text(entry["title"]),
                normalized_text=normalize_text(
                    f"{entry['title']} {entry['summary']}"
                ),
                summary=entry["summary"],
                url=entry["url"],
                source_id=source.id,
                company_id=company.id,
                cluster_id=cluster.id,
                published_at=published_at,
                ingested_at=utc_now(),
            )
        )

    session.commit()


def seed_database(session: Session) -> None:
    _seed_sources(session)
    _seed_companies(session)
    _seed_articles(session)


def _build_seed_cluster_key(company_name: str, cluster_topic: str) -> str:
    company_key = normalize_text(company_name).replace(" ", "-")
    topic_key = normalize_text(cluster_topic).replace(" ", "-")
    return f"{company_key}-{topic_key}"
