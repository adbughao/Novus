# Novus

> Student project-discovery platform linking real-world issues, tech releases, and research papers into buildable proposals.

## Status
- [x] Docker Compose stack (`db` with pgvector, `redis` with Valkey, `api`, `worker`, `web`, `proxy`)
- [x] Alembic migrations through `0012_avatars_and_builders`
- [x] Auth (`argon2` + HTTP-only JWT cookie, optional `REQUIRE_SCHOOL_EMAIL`)
- [x] Source adapters (`hackernews`, `arxiv`, `rss`, `campus_repository`, `discourse`, `stackexchange`, `github`, `openalex`)
- [x] Core REST APIs (Issues, Releases, Papers, Proposals, AI test, Presence, Reports, Admin bot pause/resume, Labs, Channels)
- [x] BYOK `LLMProvider` adapters (`none`, `openai_compatible`, `ollama`, `gemini`, `anthropic`) with secret masking filter
- [x] Safety & moderation (day-one account limits & link blocking, chat 1/2s + 20/min, expanded English & Filipino profanity filter, secret masking)
- [x] Frontend shell & core cards (responsive dark/light UI, customizable Novus character, `reduce_motion`, PWA manifest)
- [x] Labs live preview & annotation deletion; transparent AI fallback reasons (`Anthropic` 4096 `max_tokens`)
- [x] Local Docker build and integration smoke tests

![Novus home feed](docs/novus-home.png)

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

## Plan coverage

See [the plan review](docs/plan-review.md) for implemented features, remaining
verification and a five-minute demo script. The [evaluation worksheet](docs/evaluation-template.md)
is ready for real participants.

## Discovery and social features

Open Discover for a one-click random Issue with related indexed releases,
papers, public proposals and public posts. Matching uses keyword similarity
and available local semantic scores. It needs no paid AI key. Scores are
heuristics and do not establish that a solution works. Proposal generation
uses the selected Issue and indexed matches where available, or searches the
index from the entered title. Optional BYOK AI runs only when selected.
The similar-project check queries GitHub when explicitly requested.

Feeds support keyword, source, tag, time and relevance filters, numbered
pages and refresh. Crawled records are retained in the database; the monthly
archive shows up to 50 Issues by report count. Source audience scores use
available votes and comments with a bounded logarithmic scale. Sources without
such signals fall back to date and other ranking signals.

Students can manage their public profile, connections, saved items, posts and
audience in Profile. Saved items are private by default. Public submissions
and testimonials require explicit publication or consent. Trending counts
recorded engagement after the social migration and ranks up to 50 items per
category for the selected time window. Students opt into account rankings.

Administrators use the same app through Account → Open admin dashboard.
The server checks the admin role for account actions, source management,
testimonial review and leaderboard controls. To bootstrap the first trusted
administrator, an operator with database access can promote an existing account
in PostgreSQL after verifying its identity. Do not expose database access
publicly. New RSS sources are picked up by the worker within a minute.
The [captioned demo](docs/novus-demo.webm) shows the local browsing and proposal flow.

## Deployment and backups

For a public domain, set `NOVUS_SITE_ADDRESS` to the domain in `.env`, set
`PUBLIC_BASE_URL` to its HTTPS origin and enable secure cookies. Point DNS at
the server and allow inbound ports 80 and 443 for Caddy certificate issuance.
Use strong secrets and review the privacy policy before opening access.
Back up the database regularly and test restoration in a separate database.
For a binary-safe backup from PowerShell, use `docker compose exec db pg_dump -U app -Fc -f /tmp/novus-backup.dump novus`,
then `docker compose cp db:/tmp/novus-backup.dump ./novus-backup.dump`.
Keep backups outside Git and protect them as sensitive data.

The optional Reddit adapter requires approved Reddit Data API access. Set
`FEATURE_REDDIT=true`, configure the client ID, secret and a descriptive
`REDDIT_USER_AGENT`, and enable the desired source in `config/sources.yaml`.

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
# Local semantic matching

To enable CPU embeddings, set `ENABLE_LOCAL_EMBEDDINGS=true` in your local
`.env`, then rebuild with `docker compose up --build -d`. The worker image
installs CPU PyTorch and sentence-transformers. The first embedding job downloads
the MiniLM model and stores it in the `model_cache` Docker volume. This needs
internet access, additional disk space and memory. The worker processes batches
every 15 minutes. Until matches are available, Novus uses keyword similarity.

## AI providers

Sign in and choose OpenAI, Groq, OpenRouter, Gemini, Claude, or Ollama in Settings. Enter a
model ID supported by your provider. Cloud keys stay in the browser session
and are sent only when you request a connection test, proposal, or match
verification. Provider usage may incur charges.

For Ollama, set `OLLAMA_ENABLED=true` in `.env` and configure
`OLLAMA_URL` if needed. The default is
`http://host.docker.internal:11434`, suitable for Docker Desktop with
Ollama running on the host. Rebuild the stack after changing settings.

Administrators can add HTTPS OpenAI-compatible endpoints with
`OPENAI_COMPATIBLE_PROVIDERS` in `.env`, for example
`{"school_ai":"https://ai.example.edu/v1"}`. These entries appear in Settings
after rebuilding. Only configure endpoints you trust with student API keys.

## Public deployment and school email verification

Before public deployment, configure a real HTTPS domain, a strong random
`JWT_SECRET`, a strong database password, and `SECURE_COOKIES=true`.
Set `PUBLIC_BASE_URL` to the HTTPS origin. To require school email verification,
set `REQUIRE_SCHOOL_EMAIL=true` and configure `SMTP_HOST`, `SMTP_PORT`,
`SMTP_FROM`, and any required `SMTP_USERNAME` and `SMTP_PASSWORD`.
The SMTP server must support STARTTLS. The current school domain rule accepts
addresses ending in `.edu.ph`. Email delivery requires a working SMTP service.

The integration smoke test creates accounts and content. Run it only against a
disposable, migrated database and a test Valkey instance. CI provisions both.

## Campus repositories

The bundled CSV contains synthetic demonstration records labeled “Sample repository”.
Configure `config/campus_repository.yaml` for an authorized CSV, OAI-PMH or REST
repository. The worker reads this file through the Compose config mount. Set
`institution_id` to an existing institution ID and use a conservative
`default_access_level`. REST credentials are read from the named environment
variable in the worker. Add that variable to the worker environment as needed.

An administrator can create an institution through `POST /api/admin/institutions`
with its name and exact email domain. Verified accounts are associated with the
matching institution when they verify their email. Campus-only records require
a verified account in that institution. Restricted records are never returned
by the public API.

## Optional review imports

Set `FEATURE_APPSTORE=true` or `FEATURE_PLAYSTORE=true` in `.env` and enable the
corresponding source in `config/sources.yaml`. For direct developer APIs, set
`mode: api`, `token_env` to the environment variable holding the access token,
and `apps` to your authorized apps. An example App Store source follows.

```yaml
- id: app_store_reviews
  adapter: app_store_reviews
  kind: issue
  domain: software
  enabled: true
  mode: api
  token_env: APP_STORE_ACCESS_TOKEN
  apps:
    - name: My App
      id: "123456789"
      url: https://apps.apple.com/app/id123456789
```

For Google Play use `adapter: google_play_reviews`, a `package` field such as
`com.example.app` instead of `id`, and `GOOGLE_PLAY_ACCESS_TOKEN`. Supply a valid
App Store Connect JWT or Google OAuth access token respectively. Tokens must be
refreshed externally and the worker recreated after updating `.env`. The importer
currently reads the first page per app. It only imports ratings 1–3 and groups
feedback into topics. No reviewer names are stored.

For CSV imports, leave `mode` unset and supply an authorized CSV at `path` with
columns `app_name,topic,url,rating,date,excerpt`.
Use a consistent, manually reviewed topic to group complaints. Use ISO dates,
remove personal identifiers from excerpts, and include no reviewer names or
profile links. The importer accepts ratings 1–3 and stores at most 200 characters
per excerpt. Store developer APIs require authorization for the apps you manage.
See the official [Apple documentation](https://developer.apple.com/documentation/appstoreconnectapi/customer-reviews)
and [Google documentation](https://developers.google.com/android-publisher/api-ref/rest/v3/reviews/list).

## Community features and notifications

Channel owners can assign moderators and configure message retention from 1 to
30 days. Lab owners see anonymous daily visitor counts. Students can opt into the
leaderboard in their account settings. Platform admins can assign verified
institution administrators, who can manage access to their institution's papers.

For browser push notifications, generate a VAPID key pair, set `VAPID_PUBLIC_KEY`,
`VAPID_PRIVATE_KEY`, and `VAPID_SUBJECT` in `.env`, and recreate the stack.
Use a contact URI such as `mailto:admin@example.edu` for the subject. Students
must opt in from Settings. Push requires a supported browser and HTTPS or localhost.
The current notification type is squad invitations.

## Browser and accessibility checks

CI runs Playwright, axe, and Lighthouse against an isolated stack. On Windows,
build the images with `docker compose build`, install frontend dependencies with
`npm ci` inside `frontend`, then run `./scripts/verify-browser.ps1` from the
repository root. Supply `-ChromePath` if Chrome is installed elsewhere. The script
creates and removes its own test containers and database.
