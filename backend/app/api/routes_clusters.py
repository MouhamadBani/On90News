from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.core.schemas import ClusterTimelineResponse, TimelinePointOut
from app.db.session import get_session
from app.models import ArticleCluster
from app.services.intelligence import list_cluster_timeline

router = APIRouter(tags=["clusters"])


@router.get("/clusters/{cluster_id}/timeline", response_model=ClusterTimelineResponse)
def get_cluster_timeline(
    cluster_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_session),
) -> ClusterTimelineResponse:
    cluster = session.exec(
        select(ArticleCluster).where(ArticleCluster.id == cluster_id)
    ).first()
    if not cluster:
        raise HTTPException(status_code=404, detail="Cluster not found")

    timeline_items = list_cluster_timeline(
        session=session,
        cluster_id=cluster_id,
        limit=limit,
    )
    return ClusterTimelineResponse(
        cluster_id=cluster_id,
        topic=cluster.topic,
        total_snapshots=len(timeline_items),
        timeline=[
            TimelinePointOut(
                id=item.id or 0,
                snapshot_at=item.snapshot_at,
                reason=item.reason,
                article_count=item.article_count,
                unique_source_count=item.unique_source_count,
                official_source_count=item.official_source_count,
                credibility_score=item.credibility_score,
                credibility_label=item.credibility_label,
                impact_score=item.impact_score,
                impact_label=item.impact_label,
                contradiction_score=item.contradiction_score,
                contradiction_label=item.contradiction_label,
                turning_point=item.turning_point,
                explanation=item.explanation,
            )
            for item in timeline_items
        ],
    )

