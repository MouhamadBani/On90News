from collections import Counter
from difflib import SequenceMatcher

from app.core.text import tokenize_keywords


def clamp_similarity(score: float) -> float:
    return max(0.0, min(score, 1.0))


def sequence_similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    return clamp_similarity(SequenceMatcher(None, left, right).ratio())


def tokenize_for_similarity(text: str) -> list[str]:
    return tokenize_keywords(text)


def keyword_jaccard_similarity(left_tokens: list[str], right_tokens: list[str]) -> float:
    left_set = set(left_tokens)
    right_set = set(right_tokens)
    if not left_set or not right_set:
        return 0.0
    intersection = len(left_set & right_set)
    union = len(left_set | right_set)
    if union == 0:
        return 0.0
    return clamp_similarity(intersection / union)


def cosine_similarity(left_tokens: list[str], right_tokens: list[str]) -> float:
    if not left_tokens or not right_tokens:
        return 0.0

    left_counts = Counter(left_tokens)
    right_counts = Counter(right_tokens)

    dot_product = 0.0
    for token, left_value in left_counts.items():
        dot_product += left_value * right_counts.get(token, 0)

    left_norm = sum(value * value for value in left_counts.values()) ** 0.5
    right_norm = sum(value * value for value in right_counts.values()) ** 0.5

    if left_norm == 0 or right_norm == 0:
        return 0.0

    return clamp_similarity(dot_product / (left_norm * right_norm))

