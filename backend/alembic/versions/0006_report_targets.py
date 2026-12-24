"""Allow reports to reference user UUIDs as well as numeric content IDs."""

from alembic import op

revision = "0006_report_targets"
down_revision = "0005_squads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE reports ALTER COLUMN target_id TYPE text USING target_id::text")


def downgrade() -> None:
    op.execute("ALTER TABLE reports ALTER COLUMN target_id TYPE bigint USING target_id::bigint")
