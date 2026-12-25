import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { Avatar, type AvatarConfig } from "./Avatar";
import type { Feed } from "./Explore";
import { PostCard, type Post } from "./Social";

interface Entry { id: number; title: string | null }
interface TopItem { kind: string; id: number; title: string; score: number }
interface Top { enabled: boolean; items: TopItem[]; accounts: { username: string; score: number; avatar?: Partial<AvatarConfig> | null }[] }
const feeds: Feed[] = ["issues", "releases", "papers"];

export function Home({ onOpen, onProfile }: {
  onOpen: (feed: Feed | "discover" | "leaderboard" | "profile" | "proposal" | "channels") => void;
  onProfile: (name: string) => void;
}) {
  const [me, setMe] = useState<{ username: string; avatar?: Partial<AvatarConfig> | null } | null>(null);
  const [draft, setDraft] = useState("");
  const [audience, setAudience] = useState<"public" | "connections" | "private">("public");
  const [postStatus, setPostStatus] = useState("");
  const [lastPostId, setLastPostId] = useState<number | null>(null);
  const [entries, setEntries] = useState<Partial<Record<Feed, Entry[]>>>({});
  const [posts, setPosts] = useState<Post[]>([]);
  const [proposals, setProposals] = useState<{ id: number; title: string; username: string }[]>([]);
  const [testimonials, setTestimonials] = useState<{ id: number; body: string }[]>([]);
  const [top, setTop] = useState<Top | null>(null);
  const [period, setPeriod] = useState("week");
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    const syncMe = () => {
      apiRequest<{ username: string; avatar?: Partial<AvatarConfig> | null }>("/auth/me")
        .then(setMe).catch(() => setMe(null));
    };
    syncMe();
    window.addEventListener("novus-session", syncMe);
    return () => window.removeEventListener("novus-session", syncMe);
  }, []);

  useEffect(() => {
    let active = true;
    Promise.allSettled(feeds.map((feed) => apiRequest<Entry[]>(`/${feed}?limit=5`))).then((results) => {
      if (!active) return;
      const next: Partial<Record<Feed, Entry[]>> = {};
      results.forEach((r, i) => {
        if (r.status === "fulfilled") next[feeds[i]] = r.value;
        else setError("Some feeds could not be loaded.");
      });
      setEntries(next);
    });
    apiRequest<Post[]>("/social/posts").then((p) => { if (active) setPosts(p); }).catch(() => {});
    apiRequest<typeof proposals>("/discovery/proposals?limit=5").then((p) => { if (active) setProposals(p); }).catch(() => {});
    apiRequest<typeof testimonials>("/discovery/testimonials").then((t) => { if (active) setTestimonials(t); }).catch(() => {});
    apiRequest<Top>(`/discovery/top?period=${period}`).then((t) => { if (active) setTop(t); }).catch(() => {});
    return () => { active = false; };
  }, [period, revision]);

  async function publishQuickPost() {
    if (!draft.trim()) return;
    try {
      const created = await apiRequest<{ id: number }>("/social/posts", {
        method: "POST",
        body: JSON.stringify({ body: draft.trim(), audience }),
      });
      setLastPostId(created.id);
      setDraft("");
      setPostStatus("Posted!");
      setRevision((v) => v + 1);
    } catch {
      setPostStatus("Could not post. Try again.");
    }
  }

  return (
    <section className="home-layout">
      <div className="stack">
        <article className="social-card hero-card">
          <span className="eyebrow">STUDENT NETWORK</span>
          <h2>Discover ideas worth building</h2>
          <p>Explore real problems, tech releases, research papers, and student builds across Novus.</p>
          <div className="actions">
            <button className="primary" onClick={() => onOpen("discover")}>Find a random match</button>
            <button className="pill-btn" onClick={() => setRevision((v) => v + 1)}>Refresh home</button>
            <button className="pill-btn" onClick={() => onOpen("leaderboard")}>Leaderboards</button>
          </div>
        </article>

        {me && (
          <article className="social-card composer-card">
            <Avatar avatar={me.avatar} size={44} />
            <div className="stack" style={{ gap: "0.55rem" }}>
              <textarea
                aria-label="Compose a post"
                placeholder="What are you building or investigating today?"
                maxLength={2000}
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
              />
              <div className="composer-footer">
                <div className="actions">
                  <select aria-label="Post audience" value={audience} onChange={(e) => setAudience(e.target.value as typeof audience)}>
                    <option value="public">Public</option>
                    <option value="connections">Connections</option>
                    <option value="private">Only me</option>
                  </select>
                  <small>{draft.length}/2000</small>
                </div>
                <div className="actions">
                  {lastPostId && (
                    <button
                      type="button"
                      className="pill-btn"
                      onClick={() => {
                        apiRequest(`/social/posts/${lastPostId}`, { method: "DELETE" })
                          .then(() => { setLastPostId(null); setPostStatus("Post undone."); setRevision((v) => v + 1); })
                          .catch(() => setPostStatus("Could not undo post."));
                      }}
                    >
                      Undo post
                    </button>
                  )}
                  <button type="button" className="primary" disabled={!draft.trim()} onClick={() => void publishQuickPost()}>
                    Post
                  </button>
                </div>
              </div>
              {postStatus && <small role="status">{postStatus}</small>}
            </div>
          </article>
        )}

        <div className="section-heading">
          <h2>Community feed</h2>
          <button className="pill-btn" onClick={() => onOpen("profile")}>My profile</button>
        </div>

        {posts.length ? posts.map((p) => (
          <PostCard key={p.id} post={p} onChange={() => setRevision((v) => v + 1)} onProfile={onProfile} />
        )) : (
          <article className="social-card">
            <p>No public posts yet. Share what you're working on or explore an Issue.</p>
            <div className="actions">
              <button className="primary" onClick={() => onOpen("profile")}>Create a post</button>
              <button className="pill-btn" onClick={() => onOpen("issues")}>Browse issues</button>
            </div>
          </article>
        )}

        <article className="social-card stack">
          <div className="section-heading">
            <h2>Trending</h2>
            <select aria-label="Trending period" value={period} onChange={(e) => setPeriod(e.target.value)}>
              <option value="day">Last 24 hours</option>
              <option value="week">Last 7 days</option>
              <option value="month">Last 30 days</option>
            </select>
          </div>
          {top?.enabled === false ? (
            <p>Trending is currently disabled.</p>
          ) : top?.items.length ? (
            top.items.slice(0, 8).map((i, n) => (
              <div key={i.kind + i.id} className="related-row">
                <strong>{n + 1}. {i.title}</strong>
                <small>{i.kind} · {i.score} engagements</small>
              </div>
            ))
          ) : (
            <p>Engagement rankings will appear as students like, save, or mark “I am building this”.</p>
          )}
          {!!top?.accounts?.length && (
            <>
              <h3>Active students</h3>
              <div className="stack" style={{ gap: "0.4rem" }}>
                {top.accounts.slice(0, 5).map((a) => (
                  <button key={a.username} className="leader-account-btn" onClick={() => onProfile(a.username)}>
                    <span className="leader-left">
                      <Avatar avatar={a.avatar} size={28} />
                      <span>@{a.username}</span>
                    </span>
                    <small>{a.score} pts</small>
                  </button>
                ))}
              </div>
            </>
          )}
        </article>
      </div>

      <aside className="home-side stack" aria-label="Feed previews">
        {feeds.map((feed) => (
          <article className="social-card stack" key={feed}>
            <div className="section-heading">
              <h3>{feed}</h3>
              <button className="text-button" onClick={() => onOpen(feed)}>View all</button>
            </div>
            <div>
              {entries[feed]?.map((e) => feed === "issues" ? (
                <a className="preview-link" key={e.id} href={`/?issue=${e.id}`}>{e.title || "Untitled"}</a>
              ) : (
                <button className="preview-link" key={e.id} onClick={() => onOpen(feed)}>{e.title || "Untitled"}</button>
              ))}
            </div>
          </article>
        ))}

        <article className="social-card stack">
          <div className="section-heading">
            <h3>Proposals</h3>
            <button className="text-button" onClick={() => onOpen("proposal")}>Generate</button>
          </div>
          {proposals.length ? (
            <div>
              {proposals.map((p) => (
                <a className="preview-link" key={p.id} href={`/?publicProposal=${p.id}`}>
                  {p.title} <small>· @{p.username}</small>
                </a>
              ))}
            </div>
          ) : (
            <p>No public proposals shared yet.</p>
          )}
        </article>

        <article className="social-card stack">
          <h3>Community</h3>
          <p>Join Channels, customize your Lab, or collaborate in Squads.</p>
          <div className="actions">
            <button className="pill-btn" onClick={() => onOpen("channels")}>Open channels</button>
            <button className="pill-btn" onClick={() => onOpen("profile")}>Customize avatar</button>
          </div>
        </article>

        {!!testimonials.length && (
          <article className="social-card stack">
            <h3>Student feedback</h3>
            {testimonials.map((t) => (
              <blockquote key={t.id}>{t.body}<small> · Student</small></blockquote>
            ))}
          </article>
        )}
      </aside>

      {error && <p role="status">{error}</p>}
    </section>
  );
}
