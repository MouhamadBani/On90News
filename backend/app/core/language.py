from typing import Literal

LanguageCode = Literal["en", "fr"]


def normalize_language(value: str | None) -> LanguageCode:
    if value and value.lower() == "fr":
        return "fr"
    return "en"


def is_french(language: LanguageCode) -> bool:
    return language == "fr"
