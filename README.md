# Forkpoint (Novus)

> Where ideas branch.

A student idea platform that continuously collects real **Issues** (problems), **Releases** (new tech), and **Papers** (research), matches them into buildable **Proposals** (project ideas), and wraps it in a social space with a visual **Lab** portfolio and **Channels**.

## What it does
- Aggregates real-world problems, tech releases, and research papers from pluggable source adapters.
- Matches Issues to Stable (existing) and Experimental (new) solutions using local embeddings (`sentence-transformers`) and optional Bring-Your-Own-Key (BYOK) AI.
- Lets students generate feasibility-scored project Proposals, collaborate in Channels/Workshop Halls, and showcase work in a pixel-art Lab.

## Tech Stack
| Layer | Choice |
| --- | --- |
| Frontend | React + Vite + TypeScript + Tailwind CSS (PWA) |
| Backend | FastAPI (Python 3.12+) |
| Database | PostgreSQL + `pgvector` |
| Cache / Presence | Valkey (Redis-compatible) |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`, local CPU) |
| AI (Optional BYOK) | `LLMProvider` adapter (None, OpenAI-compatible, Gemini, Claude, Ollama) |
| Proxy | Caddy 2 |

## Quick Start
```bash
cp .env.example .env
docker compose up --build
```
Open `http://localhost` (API docs at `http://localhost/api/docs`).

## Project Structure
- `backend/` — FastAPI app, crawler adapters, matching pipeline, BYOK LLM providers, Alembic migrations, and tests.
- `frontend/` — React + Vite + TypeScript PWA.
- `config/` — `campus_repository.yaml` for institution repository integration.
- `docs/adr/` — Architecture Decision Records.

## Privacy & Safety
- **Invisible mode**: hides avatar and presence from other users, lab owners, and moderators; short-lived audit logs are admin-only for abuse investigation.
- **Anonymous posting**: hidden from users, visible to admins for moderation.
- **Zero-cost BYOK AI**: student API keys are sent per-request and never stored or logged.

## License
MIT
