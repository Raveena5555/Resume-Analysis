"""Optional LLM wrapper. If ANTHROPIC_API_KEY is empty the app runs fully rule-based."""
import json
import logging

from app.core.config import settings

log = logging.getLogger(__name__)


class LLMClient:
    def __init__(self) -> None:
        self._client = None

    @property
    def enabled(self) -> bool:
        return bool(settings.ANTHROPIC_API_KEY)

    def _get(self):
        if self._client is None:
            import anthropic
            self._client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        return self._client

    def complete_text(self, system: str, user: str, max_tokens: int = 400) -> str | None:
        if not self.enabled:
            return None
        try:
            msg = self._get().messages.create(
                model=settings.LLM_MODEL, max_tokens=max_tokens, system=system,
                messages=[{"role": "user", "content": user}],
            )
            return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
        except Exception:  # never break the pipeline because of the LLM
            log.exception("LLM call failed")
            return None

    def complete_json(self, system: str, user: str, max_tokens: int = 2500) -> dict | None:
        raw = self.complete_text(system, user, max_tokens)
        if not raw:
            return None
        try:
            return json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
        except (ValueError, json.JSONDecodeError):
            log.warning("LLM returned invalid JSON")
            return None


llm = LLMClient()
