# Novus implementation progress

## Working locally

- Docker Compose runs the React PWA, FastAPI, PostgreSQL/pgvector, Valkey, worker and Caddy.
- Accounts, optional school email verification, profile correction, data export and account deletion.
- Issues, Releases, Papers, source links, reactions, filters, proposals and bookmarks.
- Keyword matching by default, optional local embeddings and BYOK verification and proposals.
- Labs with portfolio settings, annotations, invitations, live avatar movement and invisible mode.
- Channels, discussion, chat, Workshop Hall, membership, moderation, slow mode and opt-in issue conversion.
- Squads, contribution points, badges, skins, reporting, blocking, admin source and bot controls.
- Scheduled sources, retry and cooldown, conditional RSS fetching, complaint filtering and issue clustering with optional local embeddings.
- Campus CSV/OAI-PMH/REST connectors and optional authorized App Store Connect and Google Play review APIs or CSV imports.
- Channel moderator roles and retention settings, anonymous Lab visitor counts, opt-in leaderboard, additional Lab items and institution administration.
- Opt-in browser push for squad invitations and configurable OpenAI-compatible providers, including Groq and OpenRouter.
- CI, migrations, unit tests, disposable-database integration smoke tests, Playwright, axe and Lighthouse.

## Verification

The local Docker stack was rebuilt and the API health endpoint returned OK. The integration smoke test exercises authentication, proposals, squads, Lab access, blocking, slow mode, WebSockets, account privacy, clustering and institution controls. Backend and frontend lint and unit tests passed during development. Playwright and axe passed against an isolated local stack, and Lighthouse checked the home page. See CI for repeatable checks.

## Deployment and external setup

- Configure a domain, HTTPS, strong secrets, SMTP and the school email policy before public launch.
- Replace the bundled synthetic campus sample with an authorized repository. Configure its institution ID and verified email domain.
- Configure a GitHub token if anonymous API limits are reached.
- Enable local embeddings and configure an AI provider only if needed.
- App Store and Google Play review imports are disabled by default. Configure authorized developer access or CSV data and enable the matching feature flag and source.
- Configure VAPID keys for browser push. Push delivery and store APIs require real credentials for live verification.
- Confirm source terms, school privacy contact, retention policy and incident response with the institution.

## Remaining validation

A real school deployment, SMTP delivery, external AI credentials, real repository permissions, and student evaluation require the corresponding services and participants. Validate source links and counts with real data, measure embedding quality and performance, and record the demo and evaluation results before launch. Direct store API access and push delivery have not been verified with live credentials.
