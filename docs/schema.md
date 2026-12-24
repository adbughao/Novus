# Database Schema

Core tables live in PostgreSQL 16 with the `vector` extension (`VECTOR(384)`):

- `institutions`: multi-school scoping (`email_domain`).
- `users`: accounts (`argon2` password hashes, `role`, `is_bot`, `rank_points`, `reputation`).
- `user_settings`: privacy, accessibility (`reduce_motion`), and non-secret BYOK preferences (`ai_provider`, `ai_base_url`, `ai_model`).
- `sources`: feed/node definitions and sync status (`last_sync_at`, `last_status`).
- `issues` & `issue_sources`: problems with `report_count`, `visibility`, `is_anonymous`, `embedding`, and `content_hash`.
- `releases`: tech news/changelogs with `embedding` and `content_hash`.
- `papers`: research items with `origin` (`outside` | `campus`), `access_level` (`public` | `campus_only` | `restricted`), `embedding`, and `content_hash`.
- `matches`: Issue-to-Release/Paper links with cosine `score`, `kind` (`stable` | `experimental`), and `verified_by` (`score_only` | `user_ai`).
- `similar_projects`: basic originality check links per Issue.
- `proposals` & `proposal_bookmarks`: student project ideas, feasibility score, and saved bookmarks.
- `issue_reactions`: "I have this too" reactions.
- Social & safety (`0003_social_and_safety.py`): `labs`, `lab_blocks`, `annotations`, `channels`, `channel_members`, `posts`, `chat_messages`, `presence_log`, `bots`, `badges`, `user_badges`, `skins`, `reports`, `user_blocks`, `audit_log`.
