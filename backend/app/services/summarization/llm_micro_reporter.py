import json
import logging
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings
from app.core.language import LanguageCode, is_french

logger = logging.getLogger(__name__)


class LlmMicroReporter:
    reporter_name = "openai-chat-completions-v1"

    @property
    def enabled(self) -> bool:
        return bool(settings.openai_api_key) and settings.signals_llm_micro_reports_enabled

    def summarize_article(
        self,
        *,
        title: str,
        summary: str | None,
        source: str,
        company: str,
        published_at: datetime,
        credibility_label: str,
        credibility_score: float,
        independent_sources: int,
        is_official_source: bool,
        impact_score: float,
        language: LanguageCode,
        fallback_text: str,
    ) -> str:
        if not self.enabled:
            return fallback_text

        prompt = _build_prompt(
            title=title,
            summary=summary,
            source=source,
            company=company,
            published_at=published_at,
            credibility_label=credibility_label,
            credibility_score=credibility_score,
            independent_sources=independent_sources,
            is_official_source=is_official_source,
            impact_score=impact_score,
            language=language,
        )
        payload = {
            "model": settings.openai_model,
            "temperature": 0.15,
            "max_tokens": 120,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an enterprise intelligence analyst assistant. "
                        "Generate a short, grounded summary from provided evidence only. "
                        "Do not fabricate facts or certainty."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        }
        endpoint = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
        request = Request(
            url=endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "One90News/1.0",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=settings.llm_timeout_seconds) as response:
                body = response.read().decode("utf-8", errors="replace")
                response_payload = json.loads(body)
        except HTTPError as error:
            logger.warning(
                "event=llm_micro_report_http_error status=%s reporter=%s",
                error.code,
                self.reporter_name,
            )
            return fallback_text
        except URLError:
            logger.warning(
                "event=llm_micro_report_network_error reporter=%s",
                self.reporter_name,
            )
            return fallback_text
        except Exception:
            logger.exception(
                "event=llm_micro_report_unexpected_error reporter=%s",
                self.reporter_name,
            )
            return fallback_text

        content = _extract_content(response_payload)
        if not content:
            return fallback_text
        sanitized = " ".join(content.split())
        return sanitized if sanitized else fallback_text


def _extract_content(payload: dict) -> str | None:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        return None
    first = choices[0] if isinstance(choices[0], dict) else {}
    message = first.get("message") if isinstance(first, dict) else None
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        fragments: list[str] = []
        for part in content:
            if not isinstance(part, dict):
                continue
            text = part.get("text")
            if isinstance(text, str):
                fragments.append(text)
        if fragments:
            return " ".join(fragments)
    return None


def _build_prompt(
    *,
    title: str,
    summary: str | None,
    source: str,
    company: str,
    published_at: datetime,
    credibility_label: str,
    credibility_score: float,
    independent_sources: int,
    is_official_source: bool,
    impact_score: float,
    language: LanguageCode,
) -> str:
    official_text = "yes" if is_official_source else "no"
    summary_text = summary.strip() if summary else "No summary provided."
    published_label = published_at.isoformat()

    if is_french(language):
        return (
            "Produis un mini resume analytique en 2 phrases maximum. "
            "N'utilise que les informations ci-dessous. "
            "Signale l'incertitude si la confirmation est faible.\n\n"
            f"Entreprise: {company}\n"
            f"Titre: {title}\n"
            f"Resume source: {summary_text}\n"
            f"Source: {source}\n"
            f"Publication: {published_label}\n"
            f"Impact score: {impact_score:.1f}\n"
            f"Credibilite: {credibility_label} ({credibility_score:.2f})\n"
            f"Sources independantes: {independent_sources}\n"
            f"Source officielle: {official_text}\n"
        )

    return (
        "Produce a concise analyst micro-summary in at most 2 sentences. "
        "Use only the evidence provided below. "
        "If confirmation is weak, explicitly state uncertainty.\n\n"
        f"Company: {company}\n"
        f"Title: {title}\n"
        f"Source summary: {summary_text}\n"
        f"Source: {source}\n"
        f"Published at: {published_label}\n"
        f"Impact score: {impact_score:.1f}\n"
        f"Credibility: {credibility_label} ({credibility_score:.2f})\n"
        f"Independent sources: {independent_sources}\n"
        f"Official source support: {official_text}\n"
    )
