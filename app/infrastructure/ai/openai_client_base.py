"""Shared base class for OpenAI-backed services."""
from __future__ import annotations

from openai import OpenAI

from app.domain.domain_constants import DEFAULT_MODEL
from app.infrastructure.app_settings import Settings
from app.infrastructure.ai.ai_call_logger import AICallLogger


class OpenAIClientBase:
    """Provides a shared OpenAI client and a logged _call helper."""

    def __init__(self, settings: Settings, model: str = DEFAULT_MODEL, ai_logger: AICallLogger | None = None) -> None:
        self.client = OpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url)
        self.model = model
        self._ai_logger = ai_logger

    def _call(self, caller: str, messages: list[dict], **kwargs):
        """Wrapper around chat.completions.create that optionally logs every call."""
        if self._ai_logger:
            with self._ai_logger.record(caller, self.model, messages) as rec:
                response = self.client.chat.completions.create(model=self.model, messages=messages, **kwargs)
                rec.set_response(response)
            return response
        return self.client.chat.completions.create(model=self.model, messages=messages, **kwargs)

