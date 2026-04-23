import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlmodel import Session, select

from app.core.language import LanguageCode, is_french
from app.core.text import normalize_text
from app.models import AlertEvent, Watchlist, WatchlistItem
from app.services.intelligence.cluster_intelligence_service import ClusterIntelligenceRecord
from app.services.intelligence.risk_service import CompanyRiskComputation

logger = logging.getLogger(__name__)

ALERT_DEDUP_HOURS = 6


@dataclass
class AlertTrigger:
    alert_type: str
    severity: str
    title: str
    message: str
    payload: dict
    company_id: int | None = None


def evaluate_alerts_for_clusters(
    session: Session,
    *,
    cluster_records: list[ClusterIntelligenceRecord],
    company_risk_map: dict[int, CompanyRiskComputation],
    language: LanguageCode = "en",
) -> list[AlertEvent]:
    watchlists = session.exec(
        select(Watchlist).where(Watchlist.is_active.is_(True))
    ).all()
    if not watchlists or not cluster_records:
        return []

    watchlist_ids = [watchlist.id for watchlist in watchlists if watchlist.id is not None]
    items = session.exec(
        select(WatchlistItem).where(
            WatchlistItem.watchlist_id.in_(watchlist_ids),
            WatchlistItem.is_active.is_(True),
        )
    ).all()
    items_by_watchlist: dict[int, list[WatchlistItem]] = {}
    for item in items:
        items_by_watchlist.setdefault(item.watchlist_id, []).append(item)

    created_alerts: list[AlertEvent] = []
    for cluster_record in cluster_records:
        for watchlist in watchlists:
            if watchlist.id is None:
                continue
            watchlist_items = items_by_watchlist.get(watchlist.id, [])
            matched = _matches_watchlist(
                watchlist_items=watchlist_items,
                cluster_record=cluster_record,
            )
            if not matched:
                continue

            triggers = _build_cluster_alert_triggers(
                cluster_record=cluster_record,
                company_risk_map=company_risk_map,
                language=language,
            )
            for trigger in triggers:
                if _recent_alert_exists(
                    session=session,
                    watchlist_id=watchlist.id,
                    cluster_id=cluster_record.cluster_id,
                    alert_type=trigger.alert_type,
                ):
                    continue
                alert = AlertEvent(
                    watchlist_id=watchlist.id,
                    company_id=trigger.company_id,
                    cluster_id=cluster_record.cluster_id,
                    alert_type=trigger.alert_type,
                    severity=trigger.severity,
                    title=trigger.title,
                    message=trigger.message,
                    payload_json=json.dumps(trigger.payload),
                    triggered_at=datetime.now(timezone.utc),
                )
                session.add(alert)
                created_alerts.append(alert)

    if created_alerts:
        logger.info(
            "event=alerts_generated total=%s watchlists=%s clusters=%s",
            len(created_alerts),
            len(watchlists),
            len(cluster_records),
        )
    return created_alerts


def list_alerts(
    session: Session,
    *,
    limit: int = 100,
    watchlist_id: int | None = None,
    unread_only: bool = False,
) -> list[AlertEvent]:
    capped_limit = max(1, min(limit, 300))
    statement = select(AlertEvent)
    if watchlist_id is not None:
        statement = statement.where(AlertEvent.watchlist_id == watchlist_id)
    if unread_only:
        statement = statement.where(AlertEvent.is_read.is_(False))
    return session.exec(
        statement.order_by(AlertEvent.triggered_at.desc(), AlertEvent.id.desc()).limit(capped_limit)
    ).all()


def _matches_watchlist(
    *,
    watchlist_items: list[WatchlistItem],
    cluster_record: ClusterIntelligenceRecord,
) -> bool:
    if not watchlist_items:
        return False

    topic_norm = normalize_text(cluster_record.topic)
    company_name_norms = {normalize_text(name) for name in cluster_record.company_names}
    company_id_norms = {str(company_id) for company_id in cluster_record.company_ids}
    for item in watchlist_items:
        value = item.normalized_entity_value
        if item.entity_type == "company":
            if value in company_name_norms or value in company_id_norms:
                return True
        elif item.entity_type == "topic":
            if value and value in topic_norm:
                return True
    return False


def _build_cluster_alert_triggers(
    *,
    cluster_record: ClusterIntelligenceRecord,
    company_risk_map: dict[int, CompanyRiskComputation],
    language: LanguageCode,
) -> list[AlertTrigger]:
    triggers: list[AlertTrigger] = []
    latest = cluster_record.timeline_latest
    previous = cluster_record.timeline_previous

    if cluster_record.impact.label in {"High", "Critical"}:
        triggers.append(
            AlertTrigger(
                alert_type="high_impact_event",
                severity="high" if cluster_record.impact.label == "Critical" else "medium",
                title=_title(
                    language,
                    en=f"High-impact event: {cluster_record.topic}",
                    fr=f"Evenement a fort impact : {cluster_record.topic}",
                ),
                message=cluster_record.impact.explanation,
                payload={
                    "impact_score": cluster_record.impact.score,
                    "impact_label": cluster_record.impact.label,
                    "cluster_id": cluster_record.cluster_id,
                },
            )
        )

    if (
        latest
        and latest.turning_point == "official_confirmation"
        and latest.official_source_count > 0
    ):
        triggers.append(
            AlertTrigger(
                alert_type="official_confirmation",
                severity="high",
                title=_title(
                    language,
                    en=f"Official confirmation: {cluster_record.topic}",
                    fr=f"Confirmation officielle : {cluster_record.topic}",
                ),
                message=_title(
                    language,
                    en="An official source is now present in this event cluster.",
                    fr="Une source officielle est maintenant presente dans ce cluster d'evenement.",
                ),
                payload={
                    "cluster_id": cluster_record.cluster_id,
                    "official_source_count": latest.official_source_count,
                },
            )
        )

    if (
        previous
        and cluster_record.contradiction.score - previous.contradiction_score >= 0.2
        and cluster_record.contradiction.label in {"Moderate", "High"}
    ):
        triggers.append(
            AlertTrigger(
                alert_type="contradiction_spike",
                severity="medium",
                title=_title(
                    language,
                    en=f"Contradiction spike: {cluster_record.topic}",
                    fr=f"Pic de contradiction : {cluster_record.topic}",
                ),
                message=cluster_record.contradiction.explanation,
                payload={
                    "cluster_id": cluster_record.cluster_id,
                    "contradiction_score": cluster_record.contradiction.score,
                    "previous_contradiction_score": previous.contradiction_score,
                },
            )
        )

    if previous and abs(cluster_record.credibility.score - previous.credibility_score) >= 1.0:
        delta = round(cluster_record.credibility.score - previous.credibility_score, 2)
        triggers.append(
            AlertTrigger(
                alert_type="credibility_shift",
                severity="medium",
                title=_title(
                    language,
                    en=f"Credibility shift: {cluster_record.topic}",
                    fr=f"Variation de credibilite : {cluster_record.topic}",
                ),
                message=_title(
                    language,
                    en=f"Cluster credibility changed by {delta:+.2f}.",
                    fr=f"La credibilite du cluster a change de {delta:+.2f}.",
                ),
                payload={
                    "cluster_id": cluster_record.cluster_id,
                    "credibility_score": cluster_record.credibility.score,
                    "previous_credibility_score": previous.credibility_score,
                    "delta": delta,
                },
            )
        )

    for company_id in cluster_record.company_ids:
        risk = company_risk_map.get(company_id)
        if not risk or risk.delta is None:
            continue
        if risk.delta >= 8.0:
            triggers.append(
                AlertTrigger(
                    alert_type="company_risk_increase",
                    severity="high" if risk.delta >= 15.0 else "medium",
                    title=_title(
                        language,
                        en=f"Risk increase: {risk.company_name}",
                        fr=f"Hausse du risque : {risk.company_name}",
                    ),
                    message=_title(
                        language,
                        en=f"Rolling risk score increased by {risk.delta:.2f} points.",
                        fr=f"Le score de risque glissant a augmente de {risk.delta:.2f} points.",
                    ),
                    payload={
                        "company_id": company_id,
                        "company_name": risk.company_name,
                        "risk_score": risk.overall_score,
                        "risk_label": risk.label,
                        "delta": risk.delta,
                    },
                    company_id=company_id,
                )
            )

    return triggers


def _recent_alert_exists(
    *,
    session: Session,
    watchlist_id: int,
    cluster_id: int,
    alert_type: str,
) -> bool:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=ALERT_DEDUP_HOURS)
    existing = session.exec(
        select(AlertEvent.id).where(
            AlertEvent.watchlist_id == watchlist_id,
            AlertEvent.cluster_id == cluster_id,
            AlertEvent.alert_type == alert_type,
            AlertEvent.triggered_at >= cutoff,
        )
    ).first()
    return bool(existing)


def _title(language: LanguageCode, *, en: str, fr: str) -> str:
    return fr if is_french(language) else en

