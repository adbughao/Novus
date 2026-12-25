import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import type { Feed } from "./Explore";
import { PostCard, type Post } from "./Social";

interface Entry { id: number; title: string | null }
interface TopItem { kind: string; id: number; title: string; score: number }
interface Top { enabled: boolean; items: TopItem[]; accounts: { username: string; score: number }[] }
const feeds: Feed[] = ["issues", "releases", "papers"];

export function Home({ onOpen, onProfile }: {
  onOpen: (feed: Feed | "discover" | "leaderboard" | "profile" | "proposal" | "channels") => void;
  onProfile: (name: string) => void;
}) {
  const [entries, setEntries] = useState<Partial<Record<Feed, Entry[]>>>({});
  const [posts, setPosts] = useState<Post[]>([]);
  const [proposals, setProposals] = useState<{ id: number; title: string; username: string }[]>([]);
  const [testimonials, setTestimonials] = useState<{ id: number; body: string }[]>([]);
  const [top, setTop] = useState<Top | null>(null);
  const [period, setPeriod] = useState("week");
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    Promise.allSettled(feeds.map((feed) => apiRequest<Entry[]>(`/${feed}?limit=5`))).then((results) => {
      if (!active) return;
      const next: Partial<Record<Feed, Entry[]>> = {};
      results.forEach((r, i) => { if (r.status === "fulfilled") next[feeds[i]] = r.value;
        else setError("Some feeds could not be loaded."); });
      setEntries(next);
    });
    apiRequest<Post[]>("/social/posts").then((p) => { if (active) setPosts(p); }).catch(() => {});
    apiRequest<typeof proposals>("/discovery/proposals?limit=5").then((p) => { if (active) setProposals(p); }).catch(() => {});
    apiRequest<typeof testimonials>("/discovery/testimonials").then((t) => { if (active) setTestimonials(t); }).catch(() => {});
    apiRequest<Top>(`/discovery/top?period=${period}`).then((t) => { if (active) setTop(t); }).catch(() => {});
    return () => { active = false; };
  }, [period, revision]);
  return <section className="home-layout">
    <div className="stack">
      <article className="social-card hero-card"><span className="eyebrow">STUDENT NETWORK</span>
        <h2>Discover ideas worth building</h2><p>Explore real problems, research and projects from the Novus community.</p>
        <div className="actions"><button className="primary" onClick={() => onOpen("discover")}>Find a random match</button>
          <button onClick={() => setRevision(revision + 1)}>Refresh home</button></div>
      </article>
      <div className="section-heading"><h2>Community feed</h2><button onClick={() => onOpen("profile")}>My profile</button></div>
      {posts.length ? posts.map((p) => <PostCard key={p.id} post={p} onChange={() => setRevision(revision + 1)}
        onProfile={onProfile} />) : <article className="social-card"><p>No public posts yet.</p>
        <button onClick={() => onOpen("profile")}>Create a post</button></article>}
      <article className="social-card stack"><div className="section-heading"><h2>Trending</h2>
        <select aria-label="Trending period" value={period} onChange={(e) => setPeriod(e.target.value)}>
          <option value="day">Last 24 hours</option><option value="week">Last 7 days</option><option value="month">Last 30 days</option>
        </select></div>
        {top?.enabled === false ? <p>Trending is currently disabled.</p> : top?.items.length
          ? top.items.slice(0, 8).map((i, n) => <div key={i.kind + i.id} className="related-row">
            {n + 1}. {i.title} <small>{i.kind} · {i.score} engagements</small></div>)
          : <p>Engagement rankings will appear as students save and like public items.</p>}
        {!!top?.accounts?.length && <><h3>Active students</h3>{top.accounts.slice(0, 5).map((a) =>
          <button key={a.username} onClick={() => onProfile(a.username)}>{a.username} · {a.score}</button>)}</>}
      </article>
    </div>
    <aside className="home-side stack" aria-label="Feed previews">
      {feeds.map((feed) => <article className="social-card stack" key={feed}>
        <div className="section-heading"><h3>{feed}</h3><button className="text-button" onClick={() => onOpen(feed)}>View all</button></div>
        {entries[feed]?.map((e) => feed === "issues"
          ? <a className="preview-link" key={e.id} href={`/?issue=${e.id}`}>{e.title || "Untitled"}</a>
          : <button className="preview-link" key={e.id} onClick={() => onOpen(feed)}>{e.title || "Untitled"}</button>)}
      </article>)}
      <article className="social-card stack">
        <div className="section-heading"><h3>Proposals</h3><button className="text-button" onClick={() => onOpen("proposal")}>Generate</button></div>
        {proposals.length
          ? proposals.map((p) => <a className="preview-link" key={p.id} href={`/?publicProposal=${p.id}`}>{p.title} <small>· {p.username}</small></a>)
          : <p>No public proposals shared yet.</p>}
      </article>
      <article className="social-card"><h3>Community</h3><p>Explore channels and student profiles.</p>
        <button onClick={() => onOpen("channels")}>Open channels</button></article>
      {!!testimonials.length && <article className="social-card"><h3>Student feedback</h3>
        {testimonials.map((t) => <blockquote key={t.id}>{t.body}<small> · Student</small></blockquote>)}</article>}
    </aside>
    {error && <p role="status">{error}</p>}
  </section>;
}
