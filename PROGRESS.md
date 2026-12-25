# Novus implementation progress

## Working locally

- Docker Compose runs the React PWA, FastAPI, PostgreSQL/pgvector, Valkey, worker and Caddy.
- Accounts, optional school email verification, profile correction, data export and account deletion.
- Issues, Releases, Papers, source links, reactions, filters, proposals and bookmarks.
- Keyword matching by default, optional local embeddings and BYOK verification and proposals.
- Labs with portfolio settings, annotations, invitations, live avatar movement and invisible mode.
- Channels, discussion, chat, Workshop Hall, membership, moderation, slow mode and opt-in issue conversion.
- Squads, contribution points, badges, skins, reporting, blocking, admin source and bot controls.
- Scheduled sources, retry and cooldown, campus CSV/OAI-PMH/REST connectors, and optional review CSV imports.
- CI, migrations, unit tests and disposable-database integration smoke tests.

## Verification

The local Docker stack was rebuilt and the API health endpoint returned OK. The integration smoke test exercises authentication, proposals, squads, Lab access, blocking, slow mode, WebSockets and account privacy. Backend and frontend lint and unit tests passed during development. See CI for repeatable checks.

## Deployment and external setup

- Configure a domain, HTTPS, strong secrets, SMTP and the school email policy before public launch.
- Replace the bundled synthetic campus sample with an authorized repository. Configure its institution ID and verified email domain.
- Configure a GitHub token if anonymous API limits are reached.
- Enable local embeddings and configure an AI provider only if needed.
- App Store and Google Play review imports are disabled by default. Use authorized CSV data and enable the matching feature flag and source.
- Confirm source terms, school privacy contact, retention policy and incident response with the institution.

## Remaining validation

A real school deployment, SMTP delivery, external AI credentials, real repository permissions, and student evaluation require the corresponding services and participants. The optional store integrations support authorized CSV imports. Direct store APIs and scraping are not configured.
