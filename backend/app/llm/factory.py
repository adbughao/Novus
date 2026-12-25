import re

from app.config import settings
from app.llm.base import LLMProvider
from app.llm.providers.anthropic import AnthropicProvider
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.none import NoneProvider
from app.llm.providers.ollama import OllamaProvider
from app.llm.providers.openai_compatible import OpenAICompatibleProvider


def make_provider(name: str, model: str | None, key: str | None) -> LLMProvider:
    if name == "none":
        return NoneProvider()
    if not model or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", model):
        raise ValueError("Invalid model")
    if name == "ollama":
        if not settings.ollama_enabled:
            raise ValueError("Ollama is disabled")
        return OllamaProvider(settings.ollama_url, model)
    if not key:
        raise ValueError("API key required")
    if name == "openai_compatible":
        return OpenAICompatibleProvider("https://api.openai.com/v1", model, key)
    if name == "gemini":
        return GeminiProvider(key, model)
    if name == "anthropic":
        return AnthropicProvider(key, model)
    raise ValueError("Unknown provider")
