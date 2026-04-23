from dataclasses import dataclass
from typing import Iterable

from app.core.language import LanguageCode, is_french
from app.core.text import normalize_text
from app.models import Article

POSITIVE_TERMS = {
    "beat",
    "growth",
    "strong",
    "upside",
    "improved",
    "upgrade",
    "gain",
    "record",
    "expansion",
}
NEGATIVE_TERMS = {
    "miss",
    "decline",
    "drop",
    "risk",
    "loss",
    "weak",
    "downgrade",
    "lawsuit",
    "investigation",
    "cut",
    "shortfall",
}
CONTRADICTION_BRIDGE_TERMS = {
    "however",
    "but",
    "despite",
    "while",
    "although",
    "yet",
}


@dataclass
class ContradictionComputation:
    score: float
    label: str
    explanation: str
    positive_claim_count: int
    negative_claim_count: int
    neutral_claim_count: int
    conflicting_source_count: int


def contradiction_label(score: float) -> str:
    if score < 0.25:
        return "Low"
    if score < 0.55:
        return "Moderate"
    return "High"


def compute_contradiction(
    evidence_articles: Iterable[Article],
    *,
    language: LanguageCode = "en",
) -> ContradictionComputation:
    articles = list(evidence_articles)
    if not articles:
        return ContradictionComputation(
            score=0.0,
            label="Low",
            explanation=_build_explanation(
                score=0.0,
                label="Low",
                positive_count=0,
                negative_count=0,
                neutral_count=0,
                conflicting_sources=0,
                language=language,
            ),
            positive_claim_count=0,
            negative_claim_count=0,
            neutral_claim_count=0,
            conflicting_source_count=0,
        )

    positive_count = 0
    negative_count = 0
    neutral_count = 0
    source_stance: dict[int, str] = {}

    for article in articles:
        stance = _infer_stance(article=article)
        if stance == "positive":
            positive_count += 1
        elif stance == "negative":
            negative_count += 1
        else:
            neutral_count += 1
        if article.source_id and article.source_id not in source_stance:
            source_stance[article.source_id] = stance

    total_non_neutral = positive_count + negative_count
    polarity_divergence = 0.0
    if total_non_neutral > 0:
        polarity_divergence = min(positive_count, negative_count) / total_non_neutral

    conflicting_sources = _count_conflicting_sources(source_stance.values())
    source_conflict_signal = 0.0
    if source_stance:
        source_conflict_signal = conflicting_sources / max(len(source_stance), 1)

    contradiction_score = round(
        min(1.0, 0.72 * polarity_divergence + 0.28 * source_conflict_signal), 4
    )
    label = contradiction_label(contradiction_score)
    explanation = _build_explanation(
        score=contradiction_score,
        label=label,
        positive_count=positive_count,
        negative_count=negative_count,
        neutral_count=neutral_count,
        conflicting_sources=conflicting_sources,
        language=language,
    )
    return ContradictionComputation(
        score=contradiction_score,
        label=label,
        explanation=explanation,
        positive_claim_count=positive_count,
        negative_claim_count=negative_count,
        neutral_claim_count=neutral_count,
        conflicting_source_count=conflicting_sources,
    )


def _infer_stance(article: Article) -> str:
    haystack = normalize_text(
        f"{article.title} {article.summary or ''} {article.normalized_text or ''}"
    )
    positive_hits = sum(1 for term in POSITIVE_TERMS if term in haystack)
    negative_hits = sum(1 for term in NEGATIVE_TERMS if term in haystack)
    bridge_hits = sum(1 for term in CONTRADICTION_BRIDGE_TERMS if term in haystack)

    if positive_hits == 0 and negative_hits == 0:
        return "neutral"
    if positive_hits > negative_hits:
        return "positive"
    if negative_hits > positive_hits:
        return "negative"
    if bridge_hits > 0:
        return "neutral"
    return "neutral"


def _count_conflicting_sources(stances: Iterable[str]) -> int:
    stance_list = [stance for stance in stances if stance in {"positive", "negative"}]
    if not stance_list:
        return 0
    positive_sources = sum(1 for stance in stance_list if stance == "positive")
    negative_sources = sum(1 for stance in stance_list if stance == "negative")
    return min(positive_sources, negative_sources)


def _build_explanation(
    *,
    score: float,
    label: str,
    positive_count: int,
    negative_count: int,
    neutral_count: int,
    conflicting_sources: int,
    language: LanguageCode,
) -> str:
    if is_french(language):
        return (
            f"Contradiction {label} ({score:.2f}) sur la base des signaux de recit: "
            f"positifs={positive_count}, negatifs={negative_count}, neutres={neutral_count}; "
            f"sources en desaccord={conflicting_sources}. "
            "Le score mesure la divergence narrative, pas la verite factuelle."
        )
    return (
        f"Contradiction {label} ({score:.2f}) based on narrative stance spread: "
        f"positive={positive_count}, negative={negative_count}, neutral={neutral_count}; "
        f"conflicting_sources={conflicting_sources}. "
        "This score reflects narrative divergence, not ground-truth verification."
    )

