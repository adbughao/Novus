# Safety & Privacy

- **Anonymous posting**: `author_id` is stored for admin accountability but never returned to non-admins.
- **Invisible mode**: writes only to `hidden:{channel}:{user}` in Valkey (30s TTL); never appears in public presence lists.
- **Access levels**: `restricted` papers are never returned by public endpoints; `campus_only` respects the `FEATURE_CAMPUS_TAB` flag.
- **PII stripping**: emails and phone numbers are stripped from crawled excerpts before storage.
- **Secret masking**: `SecretMaskingFilter` redacts `Bearer`, `X-AI-Key`, and `sk-*` patterns from logs.
- **Bot safety**: Digest Bot is template-only (no AI), labeled `[BOT]`, capped daily, requires 2+ sources, passes profanity filtering, and has an admin kill switch (`POST /admin/bots/{id}/pause`).
- **Moderation**: profanity filter on user-submitted content, reporting queue (`GET /admin/reports`), and `audit_log` for admin actions.
