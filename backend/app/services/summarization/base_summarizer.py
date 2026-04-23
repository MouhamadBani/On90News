from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from app.core.language import LanguageCode
from app.services.summarization.summary_models import BriefSummary, EvidenceItem, SourceBreakdown


@dataclass
class BriefingContext:
    briefing_type: str
    query: str | None
    cluster_id: int | None
    cluster_topic: str | None
    confidence_label: str
    credibility_score: float
    source_breakdown: SourceBreakdown
    evidence_items: list[EvidenceItem]
    weak_evidence: bool
    conflicting_evidence: bool
    generated_at: datetime
    language: LanguageCode = "en"


class BaseSummarizer(ABC):
    summarizer_name: str = "base-summarizer"

    @abstractmethod
    def summarize(self, context: BriefingContext) -> BriefSummary:
        """
        Build a grounded summary from structured evidence context.
        """
