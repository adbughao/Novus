# ADR-0003: Pluggable Source Adapters & BYOK LLMProvider

## Context
External data sources (HN, arXiv, OpenAlex, GitHub, RSS, Campus Repository) and optional AI providers (OpenAI-compatible, Gemini, Claude, Ollama, None) can fail or change.

## Decision
Define `SourceAdapter` and `LLMProvider` abstract base classes. Each external source and AI provider is an isolated adapter with retries/backoff and graceful no-AI template fallbacks.

## Consequences
- One failing source never breaks the sync pipeline.
- Zero AI hosting cost; students bring their own key per-request or use template mode.
