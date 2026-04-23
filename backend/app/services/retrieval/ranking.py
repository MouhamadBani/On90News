from dataclasses import dataclass
from datetime import datetime

from app.core.config import settings
from app.core.language import LanguageCode, is_french
from app.core.scoring import recency_weight


@dataclass
class RankingBreakdown:
    keyword_signal: float
    semantic_signal: float
    credibility_signal: float
    recency_signal: float
    official_signal: float
    impact_signal: float
    final_score: float
    explanation: str


def normalize_credibility_score(score: float) -> float:
    # Typical cluster credibility falls under roughly 0-8 in current model.
    return min(max(score / 8.0, 0.0), 1.0)


def compute_hybrid_rank(
    keyword_score: float,
    semantic_score: float,
    credibility_score: float,
    published_at: datetime,
    official_support: bool,
    impact_score: float | None = None,
    prefer_latest: bool = False,
    prefer_credible: bool = False,
    language: LanguageCode = "en",
) -> RankingBreakdown:
    keyword_signal = min(max(keyword_score, 0.0), 1.0)
    semantic_signal = min(max(semantic_score, 0.0), 1.0)
    credibility_signal = normalize_credibility_score(credibility_score)
    recency_signal = min(max(recency_weight(published_at), 0.0), 1.0)
    official_signal = 1.0 if official_support else 0.0
    impact_signal = min(max((impact_score or 0.0) / 100.0, 0.0), 1.0)

    if prefer_latest:
        recency_signal = min(1.0, recency_signal * 1.15)
    if prefer_credible:
        credibility_signal = min(1.0, credibility_signal * 1.10)

    final_score = (
        settings.keyword_weight * keyword_signal
        + settings.semantic_weight * semantic_signal
        + settings.credibility_weight * credibility_signal
        + settings.recency_weight * recency_signal
        + settings.official_weight * official_signal
    )
    if settings.ranking_include_impact and settings.ranking_impact_weight > 0:
        final_score += settings.ranking_impact_weight * impact_signal
    final_score = round(final_score, 4)

    explanation = _build_ranking_explanation(
        keyword_signal=keyword_signal,
        semantic_signal=semantic_signal,
        credibility_signal=credibility_signal,
        recency_signal=recency_signal,
        official_signal=official_signal,
        impact_signal=impact_signal,
        language=language,
    )
    return RankingBreakdown(
        keyword_signal=keyword_signal,
        semantic_signal=semantic_signal,
        credibility_signal=credibility_signal,
        recency_signal=recency_signal,
        official_signal=official_signal,
        impact_signal=impact_signal,
        final_score=final_score,
        explanation=explanation,
    )


def _build_ranking_explanation(
    keyword_signal: float,
    semantic_signal: float,
    credibility_signal: float,
    recency_signal: float,
    official_signal: float,
    impact_signal: float,
    language: LanguageCode,
) -> str:
    if is_french(language):
        impact_component = (
            f", impact={impact_signal:.3f}*{settings.ranking_impact_weight:.2f}"
            if settings.ranking_include_impact and settings.ranking_impact_weight > 0
            else ""
        )
        return (
            f"motcle={keyword_signal:.3f}*{settings.keyword_weight:.2f}, "
            f"semantique={semantic_signal:.3f}*{settings.semantic_weight:.2f}, "
            f"credibilite={credibility_signal:.3f}*{settings.credibility_weight:.2f}, "
            f"recence={recency_signal:.3f}*{settings.recency_weight:.2f}, "
            f"officiel={official_signal:.1f}*{settings.official_weight:.2f}"
            f"{impact_component}"
        )

    impact_component = (
        f", impact={impact_signal:.3f}*{settings.ranking_impact_weight:.2f}"
        if settings.ranking_include_impact and settings.ranking_impact_weight > 0
        else ""
    )
    return (
        f"keyword={keyword_signal:.3f}*{settings.keyword_weight:.2f}, "
        f"semantic={semantic_signal:.3f}*{settings.semantic_weight:.2f}, "
        f"credibility={credibility_signal:.3f}*{settings.credibility_weight:.2f}, "
        f"recency={recency_signal:.3f}*{settings.recency_weight:.2f}, "
        f"official={official_signal:.1f}*{settings.official_weight:.2f}"
        f"{impact_component}"
    )
