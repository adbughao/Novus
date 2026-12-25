"""Track ownership of student-submitted source records."""
from alembic import op

revision = "0011_student_submissions"
down_revision = "0010_social_discovery"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE releases ADD COLUMN submitted_by uuid REFERENCES users(id) ON DELETE SET NULL")
    op.execute("ALTER TABLE papers ADD COLUMN submitted_by uuid REFERENCES users(id) ON DELETE SET NULL")


def downgrade():
    op.execute("ALTER TABLE papers DROP COLUMN submitted_by")
    op.execute("ALTER TABLE releases DROP COLUMN submitted_by")
