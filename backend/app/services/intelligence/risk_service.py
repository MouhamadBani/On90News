from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import selectinload
from sqlmodel import Session, select

from app.core.config import settings
from app.core.decay import exponential_decay
from app.core.language import LanguageCode, is_french
from app.core.scoring import compute_credibility
from app.core.text import normalize_text
from app.models import Article, Company, CompanyRiskSnapshot
from app.services.analysis import compute_contradiction
from app.services.scoring.impact_service import compute_impact

NEGATIVE_RISK_TERMS = {
    "risk",
    "decline",
    "drop",
    "lawsuit",
    "investigation",
    "delay",
    "default",
    "bankruptcy",
    "warning",
    "downgrade",
    "shortfall",
    "cut",
}
POSITIVE_RISK_TERMS = {
    "growth",
    "beat",
    "upside",
    "improved",
    "upgrade",
    "record",
    "expansion",
    "rebound",
    "resolved",
}

EVENT_DIMENSION_DISTRIBUTION: dict[str, tuple[float, float, float, float]] = {
    # operational, financial, regulatory, reputational
    "operational": (0.70, 0.10, 0.05, 0.15),
    "financial": (0.10, 0.70, 0.05, 0.15),
    "regulatory": (0.05, 0.10, 0.70, 0.15),
    "legal": (0.05, 0.10, 0.65, 0.20),
    "leadership": (0.25, 0.15, 0.05, 0.55),
    "strategic": (0.30, 0.30, 0.05, 0.35),
    "general": (0.25, 0.25, 0.20, 0.30),
}


@dataclass
class CompanyRiskComputation:
    company_id: int
    company_name: str
    company_ticker: str | None
    overall_score: float
    label: str
    operational_risk: float
    financial_risk: float
    regulatory_risk: float
    reputational_risk: float
    evidence_cluster_count: int
    explanation: str
    snapshot_at: datetime
    window_hours: int
    delta: float | None


def compute_company_risks(
    session: Session,
    company_ids: list[int],
    *,
    language: LanguageCode = "en",
    persist: bool = True,
) -> dict[int, CompanyRiskComputation]:
    if not settings.risk_scoring_enabled:
        return {}

    resolved_ids = sorted({company_id for company_id in company_ids if company_id})
    if not resolved_ids:
        return {}

    now = datetime.now(timezone.utc)
    window_hours = max(settings.risk_window_hours, 1)
    window_start = now - timedelta(hours=window_hours)

    companies = session.exec(select(Company).where(Company.id.in_(resolved_ids))).all()
    companies_by_id = {company.id: company for company in companies if company.id is not None}

    articles = session.exec(
        select(Article)
        .options(selectinload(Article.source), selectinload(Article.company))
        .where(Article.company_id.in_(resolved_ids), Article.published_at >= window_start)
    ).all()
    grouped_articles: dict[int, list[Article]] = {company_id: [] for company_id in resolved_ids}
    for article in articles:
        grouped_articles.setdefault(article.company_id, []).append(article)

    results: dict[int, CompanyRiskComputation] = {}
    for company_id in resolved_ids:
        company = companies_by_id.get(company_id)
        if not company:
            continue
        company_articles = grouped_articles.get(company_id, [])
        computation = _compute_company_risk_from_articles(
            company=company,
            articles=company_articles,
            now=now,
            window_hours=window_hours,
            language=language,
        )
        if persist:
            _persist_company_risk_snapshot(session=session, computation=computation)
        results[company_id] = computation

    return results


def get_latest_company_risk_snapshot(
    session: Session,
    company_id: int,
) -> CompanyRiskSnapshot | None:
    return session.exec(
        select(CompanyRiskSnapshot)
        .where(CompanyRiskSnapshot.company_id == company_id)
        .order_by(CompanyRiskSnapshot.snapshot_at.desc(), CompanyRiskSnapshot.id.desc())
        .limit(1)
    ).first()


def list_company_risk_history(
    session: Session,
    company_id: int,
    limit: int = 20,
) -> list[CompanyRiskSnapshot]:
    capped_limit = max(1, min(limit, 200))
    rows = session.exec(
        select(CompanyRiskSnapshot)
        .where(CompanyRiskSnapshot.company_id == company_id)
        .order_by(CompanyRiskSnapshot.snapshot_at.desc(), CompanyRiskSnapshot.id.desc())
        .limit(capped_limit)
    ).all()
    return list(reversed(rows))


def _compute_company_risk_from_articles(
    *,
    company: Company,
    articles: list[Article],
    now: datetime,
    window_hours: int,
    language: LanguageCode,
) -> CompanyRiskComputation:
    if not articles:
        return CompanyRiskComputation(
            company_id=company.id or 0,
            company_name=company.name,
            company_ticker=company.ticker,
            overall_score=0.0,
            label="Low",
            operational_risk=0.0,
            financial_risk=0.0,
            regulatory_risk=0.0,
            reputational_risk=0.0,
            evidence_cluster_count=0,
            explanation=_empty_risk_explanation(language=language, window_hours=window_hours),
            snapshot_at=now,
            window_hours=window_hours,
            delta=_compute_risk_delta(previous=None, current=0.0),
        )

    grouped_by_cluster = _group_company_articles_by_cluster(articles)
    evidence_cluster_count = len(grouped_by_cluster)

    op_raw = 0.0
    fin_raw = 0.0
    reg_raw = 0.0
    rep_raw = 0.0

    for cluster_articles in grouped_by_cluster.values():
        credibility = compute_credibility(
            evidence_articles=cluster_articles,
            context_label="event cluster",
            language=language,
        )
        impact = compute_impact(evidence_articles=cluster_articles, language=language)
        contradiction = compute_contradiction(
            evidence_articles=cluster_articles,
            language=language,
        )
        negative_signal, positive_signal = _polarity_signals(cluster_articles)
        net_negative = max(
            0.0,
            settings.risk_negative_adjustment_weight * negative_signal
            - settings.risk_positive_adjustment_weight * positive_signal,
        )

        published_anchor = max(
            (article.published_at for article in cluster_articles),
            default=now,
        )
        decay = (
            exponential_decay(
                since=published_anchor,
                half_life_hours=max(settings.risk_decay_half_life_hours, 1.0),
                now=now,
            )
            if settings.decay_enabled
            else 1.0
        )
        base_intensity = (
            0.45 * (impact.score / 100.0)
            + 0.35 * min(max(credibility.score / 8.0, 0.0), 1.0)
            + 0.20 * contradiction.score
        )
        contribution = base_intensity * (0.45 + 0.55 * net_negative) * decay

        op_dist, fin_dist, reg_dist, rep_dist = EVENT_DIMENSION_DISTRIBUTION.get(
            impact.event_type,
            EVENT_DIMENSION_DISTRIBUTION["general"],
        )
        op_raw += contribution * op_dist
        fin_raw += contribution * fin_dist
        reg_raw += contribution * reg_dist
        rep_raw += contribution * rep_dist
        # Contradictions are mostly reputational risk multipliers.
        rep_raw += 0.15 * contradiction.score * decay

    operational_risk = round(_normalize_dimension(op_raw, evidence_cluster_count), 2)
    financial_risk = round(_normalize_dimension(fin_raw, evidence_cluster_count), 2)
    regulatory_risk = round(_normalize_dimension(reg_raw, evidence_cluster_count), 2)
    reputational_risk = round(_normalize_dimension(rep_raw, evidence_cluster_count), 2)

    overall_score = round(
        (
            0.25 * operational_risk
            + 0.25 * financial_risk
            + 0.25 * regulatory_risk
            + 0.25 * reputational_risk
        ),
        2,
    )
    label = _risk_label(overall_score)
    explanation = _risk_explanation(
        label=label,
        score=overall_score,
        operational=operational_risk,
        financial=financial_risk,
        regulatory=regulatory_risk,
        reputational=reputational_risk,
        evidence_cluster_count=evidence_cluster_count,
        decay_enabled=settings.decay_enabled,
        language=language,
    )
    previous_snapshot = None
    # Loaded lazily by caller when persistence runs.
    delta = _compute_risk_delta(previous=previous_snapshot, current=overall_score)
    return CompanyRiskComputation(
        company_id=company.id or 0,
        company_name=company.name,
        company_ticker=company.ticker,
        overall_score=overall_score,
        label=label,
        operational_risk=operational_risk,
        financial_risk=financial_risk,
        regulatory_risk=regulatory_risk,
        reputational_risk=reputational_risk,
        evidence_cluster_count=evidence_cluster_count,
        explanation=explanation,
        snapshot_at=now,
        window_hours=window_hours,
        delta=delta,
    )


def _persist_company_risk_snapshot(
    session: Session,
    computation: CompanyRiskComputation,
) -> None:
    previous = session.exec(
        select(CompanyRiskSnapshot)
        .where(CompanyRiskSnapshot.company_id == computation.company_id)
        .order_by(CompanyRiskSnapshot.snapshot_at.desc(), CompanyRiskSnapshot.id.desc())
        .limit(1)
    ).first()
    computation.delta = _compute_risk_delta(previous=previous, current=computation.overall_score)

    session.add(
        CompanyRiskSnapshot(
            company_id=computation.company_id,
            snapshot_at=computation.snapshot_at,
            window_hours=computation.window_hours,
            overall_risk_score=computation.overall_score,
            overall_risk_label=computation.label,
            operational_risk=computation.operational_risk,
            financial_risk=computation.financial_risk,
            regulatory_risk=computation.regulatory_risk,
            reputational_risk=computation.reputational_risk,
            evidence_cluster_count=computation.evidence_cluster_count,
            explanation=computation.explanation,
        )
    )


def _group_company_articles_by_cluster(articles: list[Article]) -> dict[int, list[Article]]:
    grouped: dict[int, list[Article]] = {}
    synthetic_seed = -1
    for article in articles:
        cluster_id = article.cluster_id if article.cluster_id is not None else synthetic_seed
        grouped.setdefault(cluster_id, []).append(article)
        if article.cluster_id is None:
            synthetic_seed -= 1
    return grouped


def _polarity_signals(articles: list[Article]) -> tuple[float, float]:
    negative_hits = 0
    positive_hits = 0
    for article in articles:
        haystack = normalize_text(f"{article.title} {article.summary or ''}")
        if any(term in haystack for term in NEGATIVE_RISK_TERMS):
            negative_hits += 1
        if any(term in haystack for term in POSITIVE_RISK_TERMS):
            positive_hits += 1

    divisor = max(len(articles), 1)
    return min(negative_hits / divisor, 1.0), min(positive_hits / divisor, 1.0)


def _normalize_dimension(raw_value: float, evidence_cluster_count: int) -> float:
    if evidence_cluster_count <= 0:
        return 0.0
    normalized = (raw_value / evidence_cluster_count) * 100.0
    return min(max(normalized, 0.0), 100.0)


def _risk_label(score: float) -> str:
    if score < 30:
        return "Low"
    if score < 55:
        return "Medium"
    if score < 75:
        return "High"
    return "Critical"


def _risk_explanation(
    *,
    label: str,
    score: float,
    operational: float,
    financial: float,
    regulatory: float,
    reputational: float,
    evidence_cluster_count: int,
    decay_enabled: bool,
    language: LanguageCode,
) -> str:
    if is_french(language):
        return (
            f"Risque {label} ({score:.2f}) sur {evidence_cluster_count} cluster(s): "
            f"operationnel={operational:.2f}, financier={financial:.2f}, "
            f"reglementaire={regulatory:.2f}, reputation={reputational:.2f}; "
            f"decroissance_signaux={'activee' if decay_enabled else 'desactivee'}."
        )
    return (
        f"Risk {label} ({score:.2f}) across {evidence_cluster_count} event clusters: "
        f"operational={operational:.2f}, financial={financial:.2f}, "
        f"regulatory={regulatory:.2f}, reputational={reputational:.2f}; "
        f"signal_decay={'enabled' if decay_enabled else 'disabled'}."
    )


def _empty_risk_explanation(language: LanguageCode, window_hours: int) -> str:
    if is_french(language):
        return (
            f"Aucun signal de risque sur la fenetre glissante de {window_hours}h. "
            "Le score reste faible tant qu'aucun cluster recent n'est detecte."
        )
    return (
        f"No risk signals were found in the rolling {window_hours}h window. "
        "Score remains Low until fresh event clusters are detected."
    )


def _compute_risk_delta(previous: CompanyRiskSnapshot | None, current: float) -> float | None:
    if previous is None:
        return None
    return round(current - previous.overall_risk_score, 2)

