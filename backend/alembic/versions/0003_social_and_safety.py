"""Add labs, channels, chat, presence log, bots, badges, skins, and moderation tables."""

from alembic import op


def execute_statements(sql: str) -> None:
    """Execute each static DDL statement separately for asyncpg."""
    for statement in sql.split(";"):
        if statement.strip():
            op.execute(statement)

revision = "0003_social_and_safety"
down_revision = "0002_core_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    execute_statements("""
    CREATE TABLE IF NOT EXISTS labs (
      user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
      access TEXT DEFAULT 'everyone',
      show_visitor_avatars BOOLEAN DEFAULT true,
      annotations_from TEXT DEFAULT 'everyone',
      skin_id INT,
      layout JSONB
    );

    CREATE TABLE IF NOT EXISTS lab_blocks (
      lab_user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      blocked_user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      PRIMARY KEY (lab_user_id, blocked_user_id)
    );

    CREATE TABLE IF NOT EXISTS annotations (
      id BIGSERIAL PRIMARY KEY,
      lab_user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      author_id UUID REFERENCES users(id) ON DELETE SET NULL,
      hotspot TEXT,
      body TEXT,
      status TEXT DEFAULT 'visible',
      created_at TIMESTAMPTZ DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS channels (
      id BIGSERIAL PRIMARY KEY,
      institution_id INT,
      name TEXT NOT NULL,
      topic TEXT,
      is_private BOOLEAN DEFAULT false,
      chat_enabled BOOLEAN DEFAULT true,
      hall_enabled BOOLEAN DEFAULT true,
      slow_mode_seconds INT DEFAULT 0,
      is_bot_channel BOOLEAN DEFAULT false,
      created_by UUID REFERENCES users(id) ON DELETE SET NULL
    );

    CREATE TABLE IF NOT EXISTS channel_members (
      channel_id BIGINT REFERENCES channels(id) ON DELETE CASCADE,
      user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      role TEXT DEFAULT 'member',
      status TEXT DEFAULT 'active',
      muted_until TIMESTAMPTZ,
      PRIMARY KEY (channel_id, user_id)
    );

    CREATE TABLE IF NOT EXISTS posts (
      id BIGSERIAL PRIMARY KEY,
      channel_id BIGINT REFERENCES channels(id) ON DELETE CASCADE,
      author_id UUID REFERENCES users(id) ON DELETE SET NULL,
      parent_id BIGINT REFERENCES posts(id) ON DELETE CASCADE,
      body TEXT NOT NULL,
      is_anonymous BOOLEAN DEFAULT false,
      source_refs JSONB,
      is_ai_generated BOOLEAN DEFAULT false,
      created_at TIMESTAMPTZ DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS chat_messages (
      id BIGSERIAL PRIMARY KEY,
      channel_id BIGINT REFERENCES channels(id) ON DELETE CASCADE,
      author_id UUID REFERENCES users(id) ON DELETE SET NULL,
      body TEXT NOT NULL,
      created_at TIMESTAMPTZ DEFAULT now(),
      deleted_at TIMESTAMPTZ
    );

    CREATE TABLE IF NOT EXISTS presence_log (
      id BIGSERIAL PRIMARY KEY,
      user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      place_type TEXT,
      place_id BIGINT,
      was_invisible BOOLEAN DEFAULT false,
      entered_at TIMESTAMPTZ DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS bots (
      user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
      purpose TEXT,
      daily_cap INT DEFAULT 5,
      paused BOOLEAN DEFAULT false,
      posted_today INT DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS badges (
      id SERIAL PRIMARY KEY,
      code TEXT UNIQUE NOT NULL,
      name TEXT NOT NULL,
      rule JSONB
    );

    CREATE TABLE IF NOT EXISTS user_badges (
      user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      badge_id INT REFERENCES badges(id) ON DELETE CASCADE,
      earned_at TIMESTAMPTZ DEFAULT now(),
      PRIMARY KEY (user_id, badge_id)
    );

    CREATE TABLE IF NOT EXISTS skins (
      id SERIAL PRIMARY KEY,
      name TEXT NOT NULL,
      unlock_rank INT DEFAULT 0,
      palette JSONB
    );

    CREATE TABLE IF NOT EXISTS reports (
      id BIGSERIAL PRIMARY KEY,
      reporter_id UUID REFERENCES users(id) ON DELETE SET NULL,
      target_type TEXT NOT NULL,
      target_id BIGINT NOT NULL,
      reason TEXT NOT NULL,
      status TEXT DEFAULT 'open',
      handled_by UUID REFERENCES users(id) ON DELETE SET NULL,
      created_at TIMESTAMPTZ DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS user_blocks (
      blocker_id UUID REFERENCES users(id) ON DELETE CASCADE,
      blocked_id UUID REFERENCES users(id) ON DELETE CASCADE,
      PRIMARY KEY (blocker_id, blocked_id)
    );

    CREATE TABLE IF NOT EXISTS audit_log (
      id BIGSERIAL PRIMARY KEY,
      actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
      action TEXT NOT NULL,
      target TEXT,
      at TIMESTAMPTZ DEFAULT now()
    );
    """)


def downgrade() -> None:
    execute_statements("""
    DROP TABLE IF EXISTS
      audit_log,
      user_blocks,
      reports,
      skins,
      user_badges,
      badges,
      bots,
      presence_log,
      chat_messages,
      posts,
      channel_members,
      channels,
      annotations,
      lab_blocks,
      labs
    CASCADE;
    """)
