from __future__ import annotations

from backend.config import settings
from backend.providers.base import LLMProvider
from backend.providers.openai_provider import OpenAILLMProvider
from backend.providers.stub import StubLLMProvider


def build_provider(runtime_mode: str | None) -> LLMProvider:
    mode = (runtime_mode or settings.runtime_mode or "stub").lower()
    if mode == "real":
        if not settings.openai_api_key:
            raise RuntimeError("SENTINEL_OPENAI_API_KEY is required for runtime_mode=real")
        return OpenAILLMProvider(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            generation_model=settings.generation_model,
            verdict_model=settings.verdict_model,
        )
    return StubLLMProvider()
