"""Social profiles, connections, saved items and feed controls."""
from alembic import op

revision = "0010_social_discovery"
down_revision = "0009_community_controls"
branch_labels = None
depends_on = None


def execute_statements(sql):
    # asyncpg accepts one statement per execution. Preserve function bodies.
    parts = sql.split("$$")
    for i in range(1, len(parts), 2):
        parts[i] = parts[i].replace(";", "\x01")
    for statement in "$$".join(parts).split(";"):
        if statement.strip():
            op.execute(statement.replace("\x01", ";"))


def upgrade():
    execute_statements("""
    ALTER TABLE users ADD COLUMN banned BOOLEAN NOT NULL DEFAULT false;
    ALTER TABLE issues ADD COLUMN audience_score REAL NOT NULL DEFAULT 0;
    ALTER TABLE releases ADD COLUMN audience_score REAL NOT NULL DEFAULT 0;
    ALTER TABLE papers ADD COLUMN audience_score REAL NOT NULL DEFAULT 0;
    CREATE TABLE social_profiles (
      user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
      bio TEXT NOT NULL DEFAULT '', show_saved BOOLEAN NOT NULL DEFAULT false
    );
    CREATE TABLE connections (
      requester UUID REFERENCES users(id) ON DELETE CASCADE,
      recipient UUID REFERENCES users(id) ON DELETE CASCADE,
      status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','accepted')),
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(), PRIMARY KEY(requester, recipient),
      CHECK (requester <> recipient)
    );
    CREATE TABLE saved_items (
      user_id UUID REFERENCES users(id) ON DELETE CASCADE,
      kind TEXT NOT NULL CHECK (kind IN ('issues','releases','papers','proposals')),
      item_id BIGINT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      PRIMARY KEY(user_id, kind, item_id)
    );
    CREATE TABLE social_posts (
      id BIGSERIAL PRIMARY KEY, author_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      body TEXT NOT NULL DEFAULT '', audience TEXT NOT NULL DEFAULT 'public'
        CHECK (audience IN ('public','connections','private')),
      item_kind TEXT, item_id BIGINT, repost_id BIGINT REFERENCES social_posts(id) ON DELETE CASCADE,
      created_at TIMESTAMPTZ NOT NULL DEFAULT now(), deleted_at TIMESTAMPTZ
    );
    CREATE TABLE social_likes (
      post_id BIGINT REFERENCES social_posts(id) ON DELETE CASCADE,
      user_id UUID REFERENCES users(id) ON DELETE CASCADE, PRIMARY KEY(post_id,user_id)
    );
    CREATE TABLE feedback (
      id BIGSERIAL PRIMARY KEY, user_id UUID REFERENCES users(id) ON DELETE SET NULL,
      category TEXT NOT NULL, body TEXT NOT NULL, created_at TIMESTAMPTZ DEFAULT now(),
      status TEXT NOT NULL DEFAULT 'open', testimonial_consent BOOLEAN NOT NULL DEFAULT false,
      testimonial_approved BOOLEAN NOT NULL DEFAULT false
    );
    CREATE TABLE feed_settings (key TEXT PRIMARY KEY, value BOOLEAN NOT NULL);
    INSERT INTO feed_settings VALUES ('leaderboard_enabled', true);
    CREATE TABLE engagement_events (
      user_id UUID REFERENCES users(id) ON DELETE CASCADE, kind TEXT NOT NULL,
      item_id BIGINT NOT NULL, action TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      PRIMARY KEY(user_id,kind,item_id,action)
    );
    CREATE FUNCTION record_engagement() RETURNS trigger LANGUAGE plpgsql AS $$
    DECLARE r jsonb; k text; i bigint; u uuid;
    BEGIN
      IF TG_OP = 'DELETE' THEN r := to_jsonb(OLD); ELSE r := to_jsonb(NEW); END IF;
      k := CASE WHEN TG_ARGV[0] = 'dynamic' THEN r->>'kind' ELSE TG_ARGV[0] END;
      i := (r->>TG_ARGV[1])::bigint; u := (r->>'user_id')::uuid;
      IF TG_OP = 'DELETE' THEN
        DELETE FROM engagement_events WHERE user_id=u AND kind=k AND item_id=i AND action=TG_ARGV[2];
        RETURN OLD;
      END IF;
      INSERT INTO engagement_events(user_id,kind,item_id,action) VALUES (u,k,i,TG_ARGV[2])
        ON CONFLICT DO NOTHING;
      RETURN NEW;
    END $$;
    CREATE TRIGGER issue_engagement AFTER INSERT OR DELETE ON issue_reactions
      FOR EACH ROW EXECUTE FUNCTION record_engagement('issues','issue_id','reaction');
    CREATE TRIGGER save_engagement AFTER INSERT OR DELETE ON saved_items
      FOR EACH ROW EXECUTE FUNCTION record_engagement('dynamic','item_id','save');
    CREATE TRIGGER proposal_engagement AFTER INSERT OR DELETE ON proposal_bookmarks
      FOR EACH ROW EXECUTE FUNCTION record_engagement('proposals','proposal_id','bookmark');
    CREATE TRIGGER social_engagement AFTER INSERT OR DELETE ON social_likes
      FOR EACH ROW EXECUTE FUNCTION record_engagement('posts','post_id','like');
    CREATE INDEX social_posts_recent ON social_posts(created_at DESC);
    CREATE INDEX saved_items_user ON saved_items(user_id, created_at DESC);
    """)


def downgrade():
    execute_statements("DROP TRIGGER social_engagement ON social_likes; DROP TRIGGER proposal_engagement ON proposal_bookmarks; DROP TRIGGER issue_engagement ON issue_reactions")
    execute_statements("DROP TABLE engagement_events; DROP FUNCTION record_engagement()")
    op.execute("DROP TABLE feed_settings, feedback, social_likes, social_posts, saved_items, connections, social_profiles")
    op.execute("ALTER TABLE users DROP COLUMN banned")
    execute_statements("ALTER TABLE issues DROP COLUMN audience_score; ALTER TABLE releases DROP COLUMN audience_score; ALTER TABLE papers DROP COLUMN audience_score")
