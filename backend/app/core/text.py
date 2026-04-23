import re


def normalize_text(value: str) -> str:
    normalized = re.sub(r"\s+", " ", value.strip().lower())
    return normalized


KEYWORD_PATTERN = re.compile(r"[a-z0-9^]+(?:[.-][a-z0-9^]+)*")


def tokenize_keywords(value: str) -> list[str]:
    normalized = normalize_text(value)
    tokens = KEYWORD_PATTERN.findall(normalized)
    # Keep one-char tokens only for index/ticker contexts like "^gspc" is multi-char anyway.
    return [token for token in tokens if len(token) > 1]
