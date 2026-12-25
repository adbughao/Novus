"""Add core content, matching, and proposal tables."""

from alembic import op


def execute_statements(sql: str) -> None:
    """Execute each static DDL statement separately for asyncpg."""
    for statement in sql.split(";"):
        if statement.strip():
            op.execute(statement)

revision = "0002_core_tables"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    execute_statements("""
    CREATE TABLE IF NOT EXISTS sources (
      id SERIAL PRIMARY KEY,
      kind TEXT NOT NULL,
      adapter TEXT NOT NULL,
      name TEXT,
      config JSONB,
      enabled BOOLEAN DEFAULT true,
      last_sync_at TIMESTAMPTZ,
      last_status TEXT
    );

    CREATE TABLE IF NOT EXISTS issues (
      id BIGSERIAL PRIMARY KEY,
      institution_id INT,
      title TEXT NOT NULL,
      pain_point TEXT,
      body TEXT,
      status TEXT DEFAULT 'open',
      field TEXT[],
      tags TEXT[],
      sdg SMALLINT[],
      domain TEXT,
      report_count INT DEFAULT 1,
      first_seen TIMESTAMPTZ DEFAULT now(),
      last_seen TIMESTAMPTZ DEFAULT now(),
      author_id UUID REFERENCES users(id),
      is_anonymous BOOLEAN DEFAULT false,
      visibility TEXT DEFAULT 'public',
      embedding VECTOR(384),
      content_hash TEXT UNIQUE
    );

    CREATE TABLE IF NOT EXISTS issue_sources (
      id BIGSERIAL PRIMARY KEY,
      issue_id BIGINT REFERENCES issues(id) ON DELETE CASCADE,
      source_id INT REFERENCES sources(id),
      url TEXT NOT NULL,
      external_id TEXT,
      seen_at TIMESTAMPTZ DEFAULT now(),
      UNIQUE (source_id, external_id)
    );

    CREATE TABLE IF NOT EXISTS releases (
      id BIGSERIAL PRIMARY KEY,
      source_id INT REFERENCES sources(id),
      title TEXT,
      changelog_summary TEXT,
      url TEXT NOT NULL,
      published_at TIMESTAMPTZ,
      tags TEXT[],
      domain TEXT,
      embedding VECTOR(384),
      content_hash TEXT UNIQUE
    );

    CREATE TABLE IF NOT EXISTS papers (
      id BIGSERIAL PRIMARY KEY,
      institution_id INT,
      origin TEXT NOT NULL,
      source_id INT REFERENCES sources(id),
      title TEXT NOT NULL,
      authors TEXT[],
      institution_name TEXT,
      department TEXT,
      year INT,
      abstract TEXT,
      ai_summary TEXT,
      keywords TEXT[],
      url TEXT NOT NULL,
      open_access BOOLEAN,
      access_level TEXT DEFAULT 'public',
      embedding VECTOR(384),
      content_hash TEXT UNIQUE
    );

    CREATE TABLE IF NOT EXISTS matches (
      id BIGSERIAL PRIMARY KEY,
      issue_id BIGINT REFERENCES issues(id) ON DELETE CASCADE,
      target_type TEXT,
      target_id BIGINT,
      score REAL,
      llm_verdict TEXT,
      kind TEXT DEFAULT 'stable',
      advantages TEXT,
      disadvantages TEXT,
      verified_by TEXT DEFAULT 'score_only',
      created_at TIMESTAMPTZ DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS similar_projects (
      id BIGSERIAL PRIMARY KEY,
      issue_id BIGINT REFERENCES issues(id) ON DELETE CASCADE,
      name TEXT,
      url TEXT,
      similarity REAL
    );

    CREATE TABLE IF NOT EXISTS proposals (
      id BIGSERIAL PRIMARY KEY,
      issue_id BIGINT REFERENCES issues(id) ON DELETE SET NULL,
      user_id UUID REFERENCES users(id) ON DELETE SET NULL,
      title TEXT NOT NULL,
      summary TEXT,
      domain TEXT,
      difficulty SMALLINT,
      est_weeks INT,
      team_size INT,
      budget_php INT,
      skills TEXT[],
      plan JSONB,
      feasibility_score REAL,
      generated_by TEXT DEFAULT 'template',
      visibility TEXT DEFAULT 'private',
      created_at TIMESTAMPTZ DEFAULT now()
    );

    CREATE TABLE IF NOT EXISTS issue_reactions (
      issue_id BIGINT REFERENCES issues(id) ON DELETE CASCADE,
      user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      PRIMARY KEY (issue_id, user_id)
    );

    CREATE TABLE IF NOT EXISTS proposal_bookmarks (
      proposal_id BIGINT REFERENCES proposals(id) ON DELETE CASCADE,
      user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      created_at TIMESTAMPTZ DEFAULT now(),
      PRIMARY KEY (proposal_id, user_id)
    );

    CREATE INDEX IF NOT EXISTS issues_embedding_idx ON issues USING hnsw (embedding vector_cosine_ops);
    CREATE INDEX IF NOT EXISTS papers_embedding_idx ON papers USING hnsw (embedding vector_cosine_ops);
    CREATE INDEX IF NOT EXISTS releases_embedding_idx ON releases USING hnsw (embedding vector_cosine_ops);
    """)


def downgrade() -> None:
    execute_statements("""
    DROP TABLE IF EXISTS
      proposal_bookmarks,
      issue_reactions,
      proposals,
      similar_projects,
      matches,
      papers,
      releases,
      issue_sources,
      issues,
      sources
    CASCADE;
    """)
