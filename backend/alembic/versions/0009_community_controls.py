"""Community controls, aggregate Lab visits and Web Push delivery."""
from alembic import op

revision = "0009_community_controls"
down_revision = "0008_issue_filters"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for sql in (
        "ALTER TABLE channels ADD COLUMN retention_days integer NOT NULL DEFAULT 30 CHECK (retention_days BETWEEN 1 AND 30)",
        "ALTER TABLE user_settings ADD COLUMN leaderboard_visible boolean NOT NULL DEFAULT false",
        "ALTER TABLE papers ADD COLUMN source_access_level text",
        """CREATE TABLE lab_visit_daily (
            owner_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            day date NOT NULL, visits integer NOT NULL DEFAULT 0, PRIMARY KEY(owner_id, day))""",
        """CREATE TABLE push_subscriptions (
            id bigserial PRIMARY KEY, user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            endpoint text NOT NULL UNIQUE, subscription jsonb NOT NULL, created_at timestamptz DEFAULT now())""",
        """CREATE TABLE push_outbox (
            id bigserial PRIMARY KEY, user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title text NOT NULL, body text NOT NULL, path text NOT NULL DEFAULT '/',
            created_at timestamptz DEFAULT now(), attempts integer NOT NULL DEFAULT 0)""",
    ):
        op.execute(sql)


def downgrade() -> None:
    for sql in ("DROP TABLE push_outbox, push_subscriptions, lab_visit_daily",
                "ALTER TABLE papers DROP COLUMN source_access_level",
                "ALTER TABLE user_settings DROP COLUMN leaderboard_visible",
                "ALTER TABLE channels DROP COLUMN retention_days"):
        op.execute(sql)
