"""Add customizable cyberpunk pixel avatars on users and issue_builders tracking."""
from alembic import op

revision = "0012_avatars_and_builders"
down_revision = "0011_student_submissions"
branch_labels = None
depends_on = None


def execute_statements(sql: str) -> None:
    parts = sql.split("$$")
    for i in range(1, len(parts), 2):
        parts[i] = parts[i].replace(";", "\x01")
    for statement in "$$".join(parts).split(";"):
        if statement.strip():
            op.execute(statement.replace("\x01", ";"))


def upgrade() -> None:
    execute_statements("""
    ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar JSONB NOT NULL DEFAULT '{}'::jsonb;

    CREATE TABLE IF NOT EXISTS issue_builders (
      issue_id BIGINT REFERENCES issues(id) ON DELETE CASCADE,
      user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      PRIMARY KEY (issue_id, user_id)
    );

    DROP TRIGGER IF EXISTS builder_engagement ON issue_builders;
    CREATE TRIGGER builder_engagement AFTER INSERT OR DELETE ON issue_builders
      FOR EACH ROW EXECUTE FUNCTION record_engagement('issues', 'issue_id', 'building');
    """)


def downgrade() -> None:
    execute_statements("""
    DROP TRIGGER IF EXISTS builder_engagement ON issue_builders;
    DROP TABLE IF EXISTS issue_builders;
    ALTER TABLE users DROP COLUMN IF EXISTS avatar;
    """)
