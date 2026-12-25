"""Add optional project discovery estimates to issues."""
from alembic import op

revision = "0008_issue_filters"
down_revision = "0007_review_sources"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for column in ("course text", "difficulty smallint", "est_weeks integer", "est_budget_php integer"):
        op.execute(f"ALTER TABLE issues ADD COLUMN {column}")


def downgrade() -> None:
    for column in ("course", "difficulty", "est_weeks", "est_budget_php"):
        op.execute(f"ALTER TABLE issues DROP COLUMN {column}")
