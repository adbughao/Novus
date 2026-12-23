# ADR-0001: PostgreSQL + pgvector

## Context
We need a relational database for users, issues, releases, papers, labs, channels, and moderation, plus vector similarity search for matching Issues to Releases and Papers.

## Decision
Use self-hosted PostgreSQL 16 with the `pgvector` extension (384-dimensional embeddings via `all-MiniLM-L6-v2` and HNSW cosine indexes).

## Consequences
- Single database to operate and back up (`pg_dump`).
- Zero external vector-DB cost or vendor lock-in.
- Local CPU embeddings keep inference cost at zero.
