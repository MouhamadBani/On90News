from dataclasses import dataclass

from app.core.text import normalize_text


@dataclass(frozen=True)
class SourceRegistryEntry:
    name: str
    domain: str
    tier: int
    is_official: bool


SOURCE_REGISTRY: list[SourceRegistryEntry] = [
    SourceRegistryEntry(name="Reuters", domain="reuters.com", tier=1, is_official=False),
    SourceRegistryEntry(name="Bloomberg", domain="bloomberg.com", tier=1, is_official=False),
    SourceRegistryEntry(name="Financial Times", domain="ft.com", tier=1, is_official=False),
    SourceRegistryEntry(name="WSJ", domain="wsj.com", tier=1, is_official=False),
    SourceRegistryEntry(name="CNBC", domain="cnbc.com", tier=2, is_official=False),
    SourceRegistryEntry(name="Forbes", domain="forbes.com", tier=2, is_official=False),
    SourceRegistryEntry(name="SEC", domain="sec.gov", tier=1, is_official=True),
]

SOURCE_REGISTRY_BY_NAME: dict[str, SourceRegistryEntry] = {
    normalize_text(entry.name): entry for entry in SOURCE_REGISTRY
}


def resolve_source_defaults(source_name: str) -> SourceRegistryEntry | None:
    return SOURCE_REGISTRY_BY_NAME.get(normalize_text(source_name))

