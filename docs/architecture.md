# Architecture

Novus uses a containerized, zero-cost open-source stack:

- **proxy** (Caddy 2): routes `/api/*` to FastAPI (`api:8000`) and everything else to the React frontend (`web:80`).
- **api** (FastAPI): stateless REST API with `root_path="/api"`, serving auth, Issues, Releases, Papers, Proposals, BYOK AI testing, Labs, Channels, Presence, Reports, and Admin routes.
- **worker** (Python + APScheduler): runs scheduled source syncs, PII stripping, deduplication, local CPU embeddings (`all-MiniLM-L6-v2`), and score-only matching.
- **db** (PostgreSQL 16 + `pgvector`): stores relational data and 384-dim embeddings with HNSW cosine indexes.
- **redis** (Valkey 8): ephemeral presence keys (30s TTL) and rate limiting.
- **web** (React + Vite + TypeScript): mobile-first dark UI with PWA manifest.

```
Browser --> Caddy (:80) --> /api/* --> FastAPI (api:8000) --> Postgres/pgvector + Valkey
                        --> /*     --> Static Web (web:80)
Worker (APScheduler) --> External Adapters --> Dedupe + Embed --> Postgres/pgvector
```
