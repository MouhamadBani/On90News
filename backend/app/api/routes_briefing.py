from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db.session import get_session
from app.services.summarization import (
    BriefRequest,
    BriefingResponse,
    BriefingService,
    ClusterBriefRequest,
)

router = APIRouter(tags=["briefings"])


@router.post("/brief", response_model=BriefingResponse)
def brief(payload: BriefRequest, session: Session = Depends(get_session)) -> BriefingResponse:
    service = BriefingService()
    return service.brief_query(session=session, request=payload)


@router.post("/brief/cluster/{cluster_id}", response_model=BriefingResponse)
def brief_cluster(
    cluster_id: int,
    payload: ClusterBriefRequest,
    session: Session = Depends(get_session),
) -> BriefingResponse:
    service = BriefingService()
    response = service.brief_cluster(
        session=session,
        cluster_id=cluster_id,
        evidence_limit=payload.evidence_limit,
        query_context=payload.query_context,
        language=payload.lang,
    )
    if not response:
        raise HTTPException(status_code=404, detail="Cluster not found")
    return response
