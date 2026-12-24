# Novus Progress

## Current integration work

- Added channel discussion feeds, chat, presence, initial Lab screens, and moderation controls.
- Added on-demand keyword-based solution comparisons with source links.
- Added optional user-key OpenAI proposal generation with a template fallback.
- Added a capped, pausable daily digest job and PWA service worker configuration with install icons.
- Remaining work includes richer Lab portfolios and avatars, channel membership and moderation tools, embedding-based matching, additional AI providers, and end-to-end security and deployment testing.

- Connected the Issues, Releases, and Papers screens to the API, including search and source links for crawled Issues.
- Added account forms and template proposal generation, saving, and listing.
- Connected scheduled crawler results to PostgreSQL and mounted the source configuration in the worker.
- Added authenticated, repeat-safe Issue reactions.
- Container integration and frontend builds still need verification on a machine with Docker and npm.

Tracks steps from `BUILD_PROMPT.md`. Note: `AGENTS.md` and `PROGRESS.md` did not exist prior to this session.

## Known Problems Fixed
- [x] Fix `docker-compose.yml` DB health check (`pg_isready -U app -d novus`)
- [x] Add `root_path="/api"` to FastAPI app in `backend/app/main.py`
- [x] Interpolate `DB_PASSWORD` into `DATABASE_URL` in `docker-compose.yml`
- [x] Keep async `env.py` in Alembic and ensure `%` escaping for passwords
- [x] Update `.gitignore` with `.env.*`, `!.env.example`, `*.log`, `.idea/`, `coverage/`
- [x] Replace old tagline in `README.md` and add Status section

## Build Order (Weekend Goal)
- [x] 1. Fix known problems and confirm hello/health API + placeholder frontend
- [x] 2. Database models and Alembic migrations (`proposal_bookmarks` added)
- [x] 3. Auth (argon2 + JWT HTTP-only cookie, `GET /me`, roles, `REQUIRE_SCHOOL_EMAIL`)
- [x] 4. Crawler base class, `RawItem`, retry/backoff runner, 5-failure auto-disable
- [x] 5. Config-driven adapters (`rss`, `discourse`, `stackexchange`, `github`, `hackernews`, `arxiv`, `openalex`) + PII stripping
- [x] 6. Sync job in worker using APScheduler + `poll_minutes` jitter + dedupe
- [x] 7. Embeddings module (`all-MiniLM-L6-v2` in worker)
- [x] 8. Score-only matching (`cosine_similarity`, threshold 0.55, Stable/Experimental rules)
- [x] 9. REST API (Issues, Releases, Papers, `me-too`, anonymous hiding, restricted paper filtering)
- [x] 10. LLM layer (`LLMProvider`, `none`, `openai_compatible`, `ollama`, `gemini`, `anthropic`, `/ai/test`, log filter)
- [x] 11. Proposal generator (feasibility score, template fallback, rate limit helper)
- [x] 12. Frontend shell, theme, reduce-motion, PWA manifest, cards
- [x] 13. Campus Repository adapter + CSV sample data (20 rows)
- [x] 14. Tests (pytest unit tests with no live network)
- [x] 15. README & docs (`architecture.md`, `schema.md`, `adapters.md`, `matching.md`, `safety.md`, ADRs 0001–0005)

## Notes / Unverified
- `docker`, `node`/`npm`, and `pytest` are not installed in the current build environment, so live container builds, frontend `npm run build`, and `pytest` execution could not be run here.
- External feed URLs and rate limits in `config/sources.yaml` are unverified until tested with live network access.
