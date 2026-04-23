from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from app.core.schemas import (
    CompanyOut,
    CompanyRiskDimensionsOut,
    CompanyRiskOut,
    CompanyRiskResponse,
)
from app.db.session import get_session
from app.models import Company
from app.services.intelligence.risk_service import (
    compute_company_risks,
    list_company_risk_history,
)

router = APIRouter(tags=["risk"])


@router.get("/risk/companies/{company_id}", response_model=CompanyRiskResponse)
def get_company_risk(
    company_id: int,
    recompute: bool = Query(default=True),
    history_limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> CompanyRiskResponse:
    company = session.exec(select(Company).where(Company.id == company_id)).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    computed = None
    if recompute:
        computed = compute_company_risks(
            session=session,
            company_ids=[company_id],
            persist=True,
            language="en",
        ).get(company_id)
        session.commit()

    history_rows = list_company_risk_history(
        session=session,
        company_id=company_id,
        limit=history_limit,
    )
    latest_snapshot = history_rows[-1] if history_rows else None

    current_risk = None
    if computed:
        current_risk = CompanyRiskOut(
            company=CompanyOut(
                id=company_id,
                name=computed.company_name,
                ticker=computed.company_ticker,
            ),
            score=computed.overall_score,
            label=computed.label,
            dimensions=CompanyRiskDimensionsOut(
                operational=computed.operational_risk,
                financial=computed.financial_risk,
                regulatory=computed.regulatory_risk,
                reputational=computed.reputational_risk,
            ),
            evidence_cluster_count=computed.evidence_cluster_count,
            explanation=computed.explanation,
            snapshot_at=computed.snapshot_at,
            window_hours=computed.window_hours,
            delta=computed.delta,
        )
    elif latest_snapshot:
        current_risk = CompanyRiskOut(
            company=CompanyOut(
                id=company_id,
                name=company.name,
                ticker=company.ticker,
            ),
            score=latest_snapshot.overall_risk_score,
            label=latest_snapshot.overall_risk_label,
            dimensions=CompanyRiskDimensionsOut(
                operational=latest_snapshot.operational_risk,
                financial=latest_snapshot.financial_risk,
                regulatory=latest_snapshot.regulatory_risk,
                reputational=latest_snapshot.reputational_risk,
            ),
            evidence_cluster_count=latest_snapshot.evidence_cluster_count,
            explanation=latest_snapshot.explanation,
            snapshot_at=latest_snapshot.snapshot_at,
            window_hours=latest_snapshot.window_hours,
            delta=None,
        )

    timeline = [
        CompanyRiskOut(
            company=CompanyOut(
                id=company_id,
                name=company.name,
                ticker=company.ticker,
            ),
            score=row.overall_risk_score,
            label=row.overall_risk_label,
            dimensions=CompanyRiskDimensionsOut(
                operational=row.operational_risk,
                financial=row.financial_risk,
                regulatory=row.regulatory_risk,
                reputational=row.reputational_risk,
            ),
            evidence_cluster_count=row.evidence_cluster_count,
            explanation=row.explanation,
            snapshot_at=row.snapshot_at,
            window_hours=row.window_hours,
            delta=None,
        )
        for row in history_rows
    ]
    return CompanyRiskResponse(
        company_risk=current_risk,
        timeline=timeline,
    )

