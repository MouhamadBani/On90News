from dataclasses import dataclass

from sqlmodel import Session, select

from app.models import EventClusterHistory

MAJOR_CONFIRMATION_JUMP_DELTA = 1.2
CONTRADICTION_SPIKE_DELTA = 0.2


@dataclass
class TimelineSnapshotInput:
    cluster_id: int
    reason: str
    article_count: int
    unique_source_count: int
    official_source_count: int
    credibility_score: float
    credibility_label: str
    impact_score: float
    impact_label: str
    contradiction_score: float
    contradiction_label: str
    explanation: str


@dataclass
class TimelineSnapshotResult:
    snapshot: EventClusterHistory
    previous: EventClusterHistory | None
    turning_point: str | None


def record_cluster_snapshot(
    session: Session,
    snapshot_input: TimelineSnapshotInput,
) -> TimelineSnapshotResult:
    previous = _latest_snapshot(
        session=session,
        cluster_id=snapshot_input.cluster_id,
    )
    turning_point = _detect_turning_point(
        previous=previous,
        current=snapshot_input,
    )
    snapshot = EventClusterHistory(
        cluster_id=snapshot_input.cluster_id,
        reason=snapshot_input.reason,
        article_count=snapshot_input.article_count,
        unique_source_count=snapshot_input.unique_source_count,
        official_source_count=snapshot_input.official_source_count,
        credibility_score=snapshot_input.credibility_score,
        credibility_label=snapshot_input.credibility_label,
        impact_score=snapshot_input.impact_score,
        impact_label=snapshot_input.impact_label,
        contradiction_score=snapshot_input.contradiction_score,
        contradiction_label=snapshot_input.contradiction_label,
        turning_point=turning_point,
        explanation=snapshot_input.explanation,
    )
    session.add(snapshot)
    session.flush()

    return TimelineSnapshotResult(
        snapshot=snapshot,
        previous=previous,
        turning_point=turning_point,
    )


def list_cluster_timeline(
    session: Session,
    cluster_id: int,
    limit: int = 50,
) -> list[EventClusterHistory]:
    capped_limit = max(1, min(limit, 200))
    items = session.exec(
        select(EventClusterHistory)
        .where(EventClusterHistory.cluster_id == cluster_id)
        .order_by(EventClusterHistory.snapshot_at.desc(), EventClusterHistory.id.desc())
        .limit(capped_limit)
    ).all()
    # Return chronological order for frontend timelines.
    return list(reversed(items))


def _latest_snapshot(session: Session, cluster_id: int) -> EventClusterHistory | None:
    return session.exec(
        select(EventClusterHistory)
        .where(EventClusterHistory.cluster_id == cluster_id)
        .order_by(EventClusterHistory.snapshot_at.desc(), EventClusterHistory.id.desc())
        .limit(1)
    ).first()


def _detect_turning_point(
    previous: EventClusterHistory | None,
    current: TimelineSnapshotInput,
) -> str | None:
    if previous is None:
        return "first_appearance"

    if previous.official_source_count == 0 and current.official_source_count > 0:
        return "official_confirmation"

    if (
        current.credibility_score - previous.credibility_score >= MAJOR_CONFIRMATION_JUMP_DELTA
        and current.unique_source_count > previous.unique_source_count
    ):
        return "major_confirmation_jump"

    if (
        current.contradiction_score - previous.contradiction_score >= CONTRADICTION_SPIKE_DELTA
        and current.contradiction_label in {"Moderate", "High"}
    ):
        return "contradiction_spike"

    return None
