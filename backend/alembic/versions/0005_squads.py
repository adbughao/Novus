"""Add student squads and invitations."""
from alembic import op

revision = "0005_squads"
down_revision = "0004_lab_invites"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for statement in (
        """CREATE TABLE squads (
            id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL,
            owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            proposal_id BIGINT REFERENCES proposals(id) ON DELETE SET NULL,
            created_at TIMESTAMPTZ DEFAULT now()
        )""",
        """CREATE TABLE squad_members (
            squad_id BIGINT REFERENCES squads(id) ON DELETE CASCADE,
            user_id UUID REFERENCES users(id) ON DELETE CASCADE,
            PRIMARY KEY (squad_id, user_id)
        )""",
        """CREATE TABLE squad_invites (
            id BIGSERIAL PRIMARY KEY,
            squad_id BIGINT NOT NULL REFERENCES squads(id) ON DELETE CASCADE,
            to_user UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            status TEXT NOT NULL DEFAULT 'pending',
            UNIQUE (squad_id, to_user)
        )""",
    ):
        op.execute(statement)


def downgrade() -> None:
    op.execute("DROP TABLE squad_invites, squad_members, squads")
