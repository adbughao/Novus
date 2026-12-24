"""Allow Lab owners to grant private access."""
from alembic import op

revision = "0004_lab_invites"
down_revision = "0003_social_and_safety"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS lab_invites (
            owner_id UUID REFERENCES users(id) ON DELETE CASCADE,
            visitor_id UUID REFERENCES users(id) ON DELETE CASCADE,
            created_at TIMESTAMPTZ DEFAULT now(),
            PRIMARY KEY (owner_id, visitor_id)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS lab_invites")
