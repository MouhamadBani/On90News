from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.core.schemas import SourceOut
from app.db.session import get_session
from app.models import Source

router = APIRouter(tags=["sources"])


@router.get("/sources", response_model=list[SourceOut])
def list_sources(session: Session = Depends(get_session)) -> list[SourceOut]:
    sources = session.exec(select(Source).order_by(Source.tier, Source.name)).all()
    return [
        SourceOut(
            id=source.id,
            name=source.name,
            tier=source.tier,
            is_official=source.is_official,
            domain=source.domain,
        )
        for source in sources
    ]

