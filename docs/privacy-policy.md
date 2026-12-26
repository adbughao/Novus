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

## Privacy Contact & Data Protection
> Replace the placeholders below before public launch. Ask your school or legal adviser to review this policy.

- **Data Protection Officer / Privacy Contact:** `[TO BE PROVIDED BY OPERATOR — name, role, email, and response hours]`
- **Repository / Platform Operator:** `[TO BE PROVIDED BY OPERATOR]`
- **Request Handling:** Users may submit access, correction, export, or deletion requests from **Account → Privacy** or by contacting the privacy contact above. Target response time: within 15 business days.

## Personal Data Breach Response Plan (Draft)
Aligned with the Philippine Data Privacy Act of 2012 (Republic Act 10173) and National Privacy Commission (NPC) guidance (subject to legal/school review):
1. **Contain immediately:** Rotate compromised secrets (`JWT_SECRET`, `DB_PASSWORD`, SMTP/API credentials), disable affected endpoints/accounts, and isolate impacted containers.
2. **Assess scope:** Review Docker logs, `audit_log`, and database access logs to identify what data (if any) was exposed and how many users are affected. Note: BYOK AI keys are never stored on the server.
3. **Notify:** If a breach meets statutory notification thresholds (sensitive personal information or risk of serious harm), prepare notification to the **National Privacy Commission (NPC)** and affected data subjects within **72 hours** of knowledge, as required by RA 10173 rules.
4. **Remediate & document:** Patch the root cause, record timeline and remediation steps internally, and update security controls before restoring normal operation.

*(Do not publish publicly until real contact details and escalation owners are filled in above.)*
