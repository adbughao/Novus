# ADR-0004: FastAPI Backend

## Context
We need a Python backend that integrates cleanly with crawlers, Pydantic validation, async SQLAlchemy, and local CPU embeddings.

## Decision
Use FastAPI with `root_path="/api"` behind Caddy, providing automatic OpenAPI docs at `/api/docs`.

## Consequences
- Strong type validation and async I/O.
- Easy integration with `sentence-transformers` and `apscheduler`.
