# ADR-0002: Polling Before WebSockets (Presence & Chat)

## Context
MVP needs presence in Workshop Halls and group chat in Channels without over-engineering real-time infrastructure.

## Decision
Use HTTP polling (10–15s for presence with 30s Valkey TTL; 3–5s for open chat) behind a `usePresence` / `useChat` hook, migrating to FastAPI WebSockets in V2.

## Consequences
- Simple, stateless API servers in MVP.
- Clean migration path by swapping transport inside frontend hooks.
