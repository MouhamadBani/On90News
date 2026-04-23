from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.core.schemas import SearchRequest, SearchResponse
from app.db.session import get_session
from app.services.search_service import execute_search

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
def search(payload: SearchRequest, session: Session = Depends(get_session)) -> SearchResponse:
    return execute_search(
        session=session,
        query_text=payload.query,
        company_filter=payload.company,
        limit=payload.limit,
        language=payload.lang,
    )
