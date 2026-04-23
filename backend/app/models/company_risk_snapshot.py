from datetime import datetime

from sqlmodel import Field, SQLModel

from app.models.base import TimestampMixin, utc_now


class CompanyRiskSnapshotBase(SQLModel):
    company_id: int = Field(foreign_key="companies.id", index=True)
    snapshot_at: datetime = Field(default_factory=utc_now, index=True)
    window_hours: int = Field(default=168, ge=1)
    overall_risk_score: float = Field(default=0.0)
    overall_risk_label: str = Field(default="Low", max_length=24)
    operational_risk: float = Field(default=0.0)
    financial_risk: float = Field(default=0.0)
    regulatory_risk: float = Field(default=0.0)
    reputational_risk: float = Field(default=0.0)
    evidence_cluster_count: int = Field(default=0, ge=0)
    explanation: str = Field(default="")


class CompanyRiskSnapshot(CompanyRiskSnapshotBase, TimestampMixin, table=True):
    __tablename__ = "company_risk_snapshots"

    id: int | None = Field(default=None, primary_key=True)
