from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlmodel import Session, select

from app.core.schemas import CompanyListResponse, CompanyOut
from app.db.session import get_session
from app.models import Company

router = APIRouter(tags=["companies"])


@router.get("/companies", response_model=CompanyListResponse)
def list_companies(
    search: str | None = Query(default=None, max_length=120),
    listed_only: bool = Query(default=True),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> CompanyListResponse:
    statement = select(Company)
    count_statement = select(func.count(Company.id))

    if listed_only:
        statement = statement.where(Company.ticker.is_not(None), Company.ticker != "")
        count_statement = count_statement.where(Company.ticker.is_not(None), Company.ticker != "")

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        statement = statement.where(
            Company.name.ilike(pattern) | Company.ticker.ilike(pattern)
        )
        count_statement = count_statement.where(
            Company.name.ilike(pattern) | Company.ticker.ilike(pattern)
        )

    companies = session.exec(
        statement.order_by(Company.name.asc()).offset(offset).limit(limit)
    ).all()
    total = int(session.exec(count_statement).one())

    return CompanyListResponse(
        total_results=total,
        results=[
            CompanyOut(
                id=company.id or 0,
                name=company.name,
                ticker=company.ticker,
            )
            for company in companies
        ],
    )
