# Novus

> Student project-discovery platform linking real-world issues, tech releases, and research papers into buildable proposals.

## Status
- [x] Docker Compose stack (`db` with pgvector, `redis` with Valkey, `api`, `worker`, `web`, `proxy`)
- [x] Alembic migrations (`0001_initial_schema`, `0002_core_tables`, `0003_social_and_safety`)
- [x] Auth (`argon2` + HTTP-only JWT cookie, optional `REQUIRE_SCHOOL_EMAIL`)
- [x] Source adapters (`hackernews`, `arxiv`, `rss`, `campus_repository`, `discourse`, `stackexchange`, `github`, `openalex`)
- [x] Core REST APIs (Issues, Releases, Papers, Proposals, AI test, Presence, Reports, Admin bot pause/resume, Labs, Channels)
- [x] BYOK `LLMProvider` adapters (`none`, `openai_compatible`, `ollama`, `gemini`, `anthropic`) with secret masking filter
- [x] Frontend shell & core cards (dark neon/pixel theme, `reduce_motion`, PWA manifest)
- [ ] Live Docker end-to-end verification (Docker Desktop / Node / pytest not yet installed in this build environment)

## What it does
- Aggregates real-world **Issues** (problems), **Releases** (new tech), and **Papers** (research) from pluggable source adapters.
- Matches Issues to **Stable** (existing) and **Experimental** (new) solutions using local embeddings (`sentence-transformers`) and optional Bring-Your-Own-Key (BYOK) AI.
- Lets students generate feasibility-scored project **Proposals**, collaborate in **Channels**, and showcase work in a **Lab** portfolio.

## Tech Stack
| Layer | Choice |
| --- | --- |
| Frontend | React + Vite + TypeScript (PWA) |
| Backend | FastAPI (Python 3.12+) |
| Database | PostgreSQL 16 + `pgvector` |
| Cache / Presence | Valkey (Redis-compatible) |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`, local CPU in worker) |
| AI (Optional BYOK) | `LLMProvider` adapter (None, OpenAI-compatible, Gemini, Claude, Ollama) |
| Proxy | Caddy 2 |

## Quick Start
```bash
cp .env.example .env
# Edit DB_PASSWORD and JWT_SECRET in .env
docker compose up --build
```
Open `http://localhost` (API docs at `http://localhost/api/docs`).

## Project Structure
- `backend/` — FastAPI app, crawler adapters, matching pipeline, BYOK LLM providers, Alembic migrations, and tests.
- `frontend/` — React + Vite + TypeScript PWA.
- `config/` — `sources.yaml` and `campus_repository.yaml`.
- `docs/` — architecture, schema, adapters, matching, safety, privacy policy, evaluation template, and ADRs (`0001`–`0005`).

## Privacy & Safety
- **Invisible mode**: hides avatar and presence from other users, lab owners, and moderators; short-lived audit logs are admin-only for abuse investigation.
- **Anonymous posting**: hidden from users, visible to admins for moderation.
- **Zero-cost BYOK AI**: student API keys are sent per-request in `X-AI-Key` and never stored or logged.

## License
MIT
