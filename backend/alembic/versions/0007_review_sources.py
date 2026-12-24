"""Track review provenance without retaining reviewer identities."""
from alembic import op

revision = "0007_review_sources"
down_revision = "0006_report_targets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE issues ADD COLUMN origin text NOT NULL DEFAULT 'web'")
    for column in ("store text", "app_name text", "rating smallint", "excerpt text"):
        op.execute(f"ALTER TABLE issue_sources ADD COLUMN {column}")


def downgrade() -> None:
    for column in ("store", "app_name", "rating", "excerpt"):
        op.execute(f"ALTER TABLE issue_sources DROP COLUMN {column}")
    op.execute("ALTER TABLE issues DROP COLUMN origin")
