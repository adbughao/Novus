# Novus Privacy Policy (Draft)

> Note: Ask your school or adviser to review this policy before public launch. Aligned with the principles of the Philippine Data Privacy Act of 2012 (Republic Act 10173).

## Data We Collect
- Account basics: email address and username.
- Passwords are stored only as `argon2` hashes, never plain text.
- Presence data in Channels/Workshop Halls is stored in Valkey with a 30-second expiry.
- Short-lived presence audit logs (`presence_log`) are purged after 14 days.
- Chat messages are purged after 30 days.

## Anonymity & Invisible Mode
- **Anonymous posting**: your identity is hidden from other users, **never from admins**, so moderation and abuse investigations remain possible.
- **Invisible mode**: your avatar and presence are hidden from other users, lab owners, and channel moderators. Only admins may inspect short-lived presence audit logs for abuse cases.

## Social profiles
- Saved items are private unless you opt to show publicly accessible saved items.
- Posts can be public, limited to accepted connections, or private. You can edit the audience or delete a post.
- Public engagement can contribute to aggregated rankings. Account rankings are opt-in.
- Feedback is private unless you explicitly consent to anonymous testimonial publication and an administrator approves it.

## Bring-Your-Own-Key (BYOK) AI
- Student API keys are kept only for the current browser session (`sessionStorage`) and sent per request via the `X-AI-Key` header.
- The server never stores or logs API keys (enforced by `SecretMaskingFilter`).
- When you trigger an AI action, the Issue text and your Proposal constraints are sent to the AI provider you selected.

## Your Rights
- You may access, correct, export, or delete your account data.
- Account deletion disables sign-in and removes profile identifiers and Lab settings. Public contributions and moderation records may remain under a de-identified account.
- Extra uses (such as converting channel posts into anonymized Issues) require explicit opt-in consent.

Before deployment, the institution must publish its privacy contact and
incident response procedure here. The platform operator should review retention
and deletion practices with the institution.
