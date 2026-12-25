"""Initial schema for Novus."""

from alembic import op


def execute_statements(sql: str) -> None:
    """Execute each static DDL statement separately for asyncpg."""
    for statement in sql.split(";"):
        if statement.strip():
            op.execute(statement)

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    execute_statements("""
    CREATE TABLE IF NOT EXISTS institutions (
      id SERIAL PRIMARY KEY,
      name TEXT NOT NULL,
      email_domain TEXT,
      created_at TIMESTAMPTZ DEFAULT now()
    );
    CREATE TABLE IF NOT EXISTS users (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      institution_id INT REFERENCES institutions(id),
      email TEXT UNIQUE NOT NULL,
      email_verified BOOLEAN DEFAULT false,
      password_hash TEXT NOT NULL,
      username TEXT UNIQUE NOT NULL,
      role TEXT NOT NULL DEFAULT 'student',
      is_bot BOOLEAN DEFAULT false,
      rank_points INT DEFAULT 0,
      reputation INT DEFAULT 0,
      created_at TIMESTAMPTZ DEFAULT now(),
      deleted_at TIMESTAMPTZ
    );
    CREATE TABLE IF NOT EXISTS user_settings (
      user_id UUID PRIMARY KEY REFERENCES users(id),
      invisible_default BOOLEAN DEFAULT false,
      hall_enabled BOOLEAN,
      reduce_motion BOOLEAN DEFAULT false,
      anon_hall_mode TEXT DEFAULT 'hidden',
      consent_feed_issues BOOLEAN DEFAULT false,
      ai_provider TEXT DEFAULT 'none',
      ai_base_url TEXT,
      ai_model TEXT
    );
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS user_settings, users, institutions CASCADE;")
