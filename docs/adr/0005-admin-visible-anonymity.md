# ADR-0005: Admin-Visible Anonymity

## Context
Students need safe anonymous posting for sharing frustrations, while moderators need accountability to prevent harassment and spam.

## Decision
Store the real `author_id` in the database alongside `is_anonymous = true`, but strip `author_id` from all non-admin API responses.

## Consequences
- Users see anonymous posts without identities.
- Admins can investigate abuse reports and enforce moderation.
