import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { Avatar, type AvatarConfig } from "./Avatar";
import { AvatarBuilder } from "./AvatarBuilder";

type Kind = "issues" | "releases" | "papers" | "proposals";
type Audience = "public" | "connections" | "private";
export interface Post { id: number; body: string; audience: Audience; username: string; avatar?: Partial<AvatarConfig> | null; own: boolean;
  likes: number; liked: boolean; item_kind?: Kind; item_id?: number; item_title?: string;
  repost_id?: number; original_body?: string }
interface Profile { username: string; bio: string; show_saved: boolean; avatar?: Partial<AvatarConfig> | null; is_owner: boolean;
  connection: string | null; incoming: boolean; posts: Post[]; saved: { kind: Kind; item_id: number; title: string }[] }

export function SaveButton({ kind, id }: { kind: Kind; id: number }) {
  const [saved, setSaved] = useState(false);
  const [status, setStatus] = useState("");
  useEffect(() => {
    let active = true;
    const sync = () => { getSaved().then((rows) => {
      if (active) setSaved(rows.some((r) => r.kind === kind && r.item_id === id));
    }).catch(() => {}); };
    sync();
    window.addEventListener("novus-saved", sync);
    window.addEventListener("novus-session", sync);
    return () => { active = false; window.removeEventListener("novus-saved", sync); window.removeEventListener("novus-session", sync); };
  }, [kind, id]);
  async function toggle() {
    try {
      await apiRequest(`/social/saved/${kind}/${id}`, { method: saved ? "DELETE" : "POST" });
      setSaved(!saved); setStatus(saved ? "Removed from saved." : "Saved to your profile.");
      savedCache = null; window.dispatchEvent(new Event("novus-saved"));
    } catch { setStatus("Sign in to save this item."); }
  }
  return <span className="save-action"><button className={saved ? "pill-btn active" : "pill-btn"} onClick={() => void toggle()}>{saved ? "Unsave" : "Save"}</button>
    {status && <small role="status">{status}</small>}</span>;
}

let savedCache: Promise<{ kind: Kind; item_id: number }[]> | null = null;
window.addEventListener("novus-session", () => { savedCache = null; });
function getSaved() {
  if (!savedCache) savedCache = apiRequest<{ kind: Kind; item_id: number }[]>("/social/saved")
    .catch((err: unknown) => { savedCache = null; throw err; });
  return savedCache;
}

export function PostCard({ post, onChange, onProfile }: {
  post: Post; onChange: () => void; onProfile?: (name: string) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [body, setBody] = useState(post.body);
  const [audience, setAudience] = useState<Audience>(post.audience);
  const [status, setStatus] = useState("");
  async function action(path: string, method: string, data?: object) {
    try {
      await apiRequest(path, { method, body: data ? JSON.stringify(data) : undefined });
      setEditing(false); setStatus(""); onChange();
    } catch { setStatus("Could not complete action. Sign in and try again."); }
  }
  return <article className="social-card">
    <div className="post-heading"><Avatar avatar={post.avatar} size={42} />
      <div><button className="text-button" onClick={() => onProfile?.(post.username)}><strong>@{post.username}</strong></button>
        <small>{post.audience}</small></div></div>
    {editing ? <div className="stack"><textarea value={body} onChange={(e) => setBody(e.target.value)} maxLength={2000} />
      <AudienceSelect value={audience} onChange={setAudience} />
      <div className="actions">
        <button className="primary" onClick={() => void action(`/social/posts/${post.id}`, "PATCH", { body, audience })}>Save changes</button>
        <button onClick={() => setEditing(false)}>Cancel</button>
      </div></div> : <p className="post-body">{post.body}</p>}
    {post.item_kind && <div className="tag-chip accent" style={{ display: "inline-block", marginBottom: "0.45rem" }}>Attached {post.item_kind}: {post.item_title || "Unavailable"}</div>}
    {post.repost_id && <blockquote>{post.original_body || "Original post is no longer public."}</blockquote>}
    <div className="card-actions">
      <button className={post.liked ? "pill-btn active" : "pill-btn"} onClick={() => void action(`/social/posts/${post.id}/like`, post.liked ? "DELETE" : "POST")}>
        {post.liked ? "Liked" : "Like"} · {post.likes}</button>
      {post.audience === "public" && <button className="pill-btn" onClick={() => void action("/social/posts", "POST", { repost_id: post.id })}>Repost</button>}
      {post.own && <><button className="pill-btn" onClick={() => setEditing(!editing)}>Edit audience</button>
        <button className="pill-btn" onClick={() => { if (window.confirm("Delete this post?")) void action(`/social/posts/${post.id}`, "DELETE"); }}>Delete</button></>}
    </div>{status && <small role="status">{status}</small>}
  </article>;
}

function AudienceSelect({ value, onChange }: { value: Audience; onChange: (v: Audience) => void }) {
  return <label>Audience <select value={value} onChange={(e) => onChange(e.target.value as Audience)}>
    <option value="public">Public</option><option value="connections">Connections</option>
    <option value="private">Only me</option></select></label>;
}

export function Social({ initialName }: { initialName?: string }) {
  const [me, setMe] = useState("");
  const [name, setName] = useState("");
  const [people, setPeople] = useState<string[]>([]);
  const [profile, setProfile] = useState<Profile | null>(null);
  const [bio, setBio] = useState("");
  const [showSaved, setShowSaved] = useState(false);
  const [body, setBody] = useState("");
  const [audience, setAudience] = useState<Audience>("public");
  const [attachment, setAttachment] = useState("");
  const [itemId, setItemId] = useState("");
  const [status, setStatus] = useState("");
  const [lastPostId, setLastPostId] = useState<number | null>(null);
  const [connections, setConnections] = useState<{ username: string; status: string; incoming: boolean }[]>([]);
  const [feedback, setFeedback] = useState("");
  const [category, setCategory] = useState("feedback");
  const [testimonial, setTestimonial] = useState(false);
  const [submissionKind, setSubmissionKind] = useState<"releases" | "papers">("papers");
  const [submissionTitle, setSubmissionTitle] = useState("");
  const [submissionSummary, setSubmissionSummary] = useState("");
  const [submissionUrl, setSubmissionUrl] = useState("");
  const [submissions, setSubmissions] = useState<{ kind: "issues" | "releases" | "papers"; id: number;
    title: string; visibility: string }[]>([]);
  async function loadSubmissions() {
    try { setSubmissions(await apiRequest("/social/submissions")); }
    catch { setStatus("Could not load submissions."); }
  }
  async function load(target: string) {
    try {
      const p = await apiRequest<Profile>(`/social/profile/${encodeURIComponent(target)}`);
      setProfile(p); setName(target); setBio(p.bio); setShowSaved(p.show_saved); setStatus("");
    } catch { setStatus("Profile unavailable."); }
  }
  useEffect(() => {
    apiRequest<{ username: string }>("/auth/me").then((u) => { setMe(u.username); void load(initialName || u.username); })
      .catch(() => { if (initialName) void load(initialName); else setStatus("Sign in to manage your profile."); });
  }, []);
  useEffect(() => {
    if (name.length < 2) { setPeople([]); return; }
    let active = true;
    const timer = window.setTimeout(() => {
      apiRequest<string[]>(`/social/people?q=${encodeURIComponent(name)}`).then((p) => { if (active) setPeople(p); }).catch(() => {});
    }, 300);
    return () => { active = false; window.clearTimeout(timer); };
  }, [name]);
  async function action(path: string, method: string, data?: object) {
    try {
      await apiRequest(path, { method, body: data ? JSON.stringify(data) : undefined });
      if (profile) await load(profile.username);
      setStatus("Updated.");
    } catch { setStatus("Could not update. Check your account and try again."); }
  }
  async function publish() {
    try {
      const created = await apiRequest<{ id: number }>("/social/posts", { method: "POST", body: JSON.stringify({
        body, audience, ...(attachment && itemId ? { item_kind: attachment, item_id: Number(itemId) } : {}),
      }) });
      setLastPostId(created.id); setBody(""); setItemId(""); await load(me); setStatus("Post published.");
    } catch { setStatus("Could not publish. Check the attachment and sign in."); }
  }
  return <section className="stack">
    <form className="actions" onSubmit={(e) => { e.preventDefault(); void load(name); }}>
      <label>Find a student <input list="student-results" value={name} onChange={(e) => setName(e.target.value)} required /></label>
      <datalist id="student-results">{people.map((p) => <option key={p} value={p} />)}</datalist>
      <button>View profile</button>{me && <button type="button" onClick={() => void load(me)}>My profile</button>}
    </form>
    {status && <p role="status">{status}</p>}
    {lastPostId && <button onClick={() => { apiRequest(`/social/posts/${lastPostId}`, { method: "DELETE" })
      .then(() => { setLastPostId(null); setStatus("Post undone."); if (me) void load(me); })
      .catch(() => setStatus("Could not undo post.")); }}>Undo last post</button>}
    {profile && <>
      <article className="social-card stack"><div className="post-heading"><Avatar avatar={profile.avatar} size={68} label={`${profile.username}'s cyberpunk pixel character`} />
        <div><h2>@{profile.username}</h2><small>Student profile</small>
          <div><a href={`/?profile=${encodeURIComponent(profile.username)}`}>Profile link ↗</a></div></div></div>
        {profile.is_owner ? <div className="stack">
          <details>
            <summary>Customize cyberpunk pixel character</summary>
            <div style={{ marginTop: "0.75rem" }}>
              <AvatarBuilder initial={profile.avatar} onSaved={(av) => setProfile({ ...profile, avatar: av })} />
            </div>
          </details>
          <label>Bio <textarea value={bio} maxLength={500} onChange={(e) => setBio(e.target.value)} /></label>
          <label><input type="checkbox" checked={showSaved} onChange={(e) => setShowSaved(e.target.checked)} /> Show public saved items</label>
          <button className="primary" style={{ width: "fit-content" }} onClick={() => void action("/social/profile", "PATCH", { bio, show_saved: showSaved })}>Update profile</button>
        </div> : <><p>{profile.bio || "No bio yet."}</p>
          <div className="actions">
          {!profile.connection ? <button className="primary" onClick={() => void action(`/social/connections/${profile.username}`, "POST")}>Add connection</button>
            : <><span className="tag-chip accent">{profile.connection}</span>{profile.incoming && profile.connection === "pending" &&
              <button className="primary" onClick={() => void action(`/social/connections/${profile.username}/accept`, "POST")}>Accept</button>}
              <button className="pill-btn" onClick={() => void action(`/social/connections/${profile.username}`, "DELETE")}>Remove connection</button></>}
          </div>
        </>}
      </article>
      {profile.is_owner && <article className="social-card stack">
        <h3>Create a post</h3><textarea aria-label="Post text" placeholder="Share an idea or update" value={body}
          onChange={(e) => setBody(e.target.value)} maxLength={2000} />
        <AudienceSelect value={audience} onChange={setAudience} />
        <label>Attach item <select value={attachment} onChange={(e) => setAttachment(e.target.value)}>
          <option value="">None</option>{["issues","releases","papers","proposals"].map((k) => <option key={k}>{k}</option>)}
        </select></label>
        {attachment && <label>Item ID <input type="number" min="1" value={itemId} onChange={(e) => setItemId(e.target.value)} /></label>}
        <button onClick={() => void publish()}>Publish post</button>
      </article>}
      <h3>Saved items</h3>{profile.saved.length ? profile.saved.map((s) => <p key={s.kind + s.item_id}>{s.kind} · {s.title}
        {profile.is_owner && <button onClick={() => void action(`/social/saved/${s.kind}/${s.item_id}`, "DELETE")}>Remove</button>}</p>)
        : <p>No visible saved items.</p>}
      <h3>Posts</h3>{profile.posts.map((p) => <PostCard key={p.id} post={p} onChange={() => void load(profile.username)}
        onProfile={(n) => void load(n)} />)}
    </>}
    {me && <><button onClick={() => { apiRequest<typeof connections>("/social/connections").then(setConnections)
      .catch(() => setStatus("Could not load connections.")); }}>View connections</button>
      {connections.map((c) => <p key={c.username}><button onClick={() => void load(c.username)}>{c.username}</button> · {c.status}</p>)}
      <form className="social-card stack" onSubmit={(e) => {
        e.preventDefault();
        apiRequest("/social/submissions", { method: "POST", body: JSON.stringify({
          kind: submissionKind, title: submissionTitle, summary: submissionSummary, url: submissionUrl,
        }) }).then(() => { setSubmissionTitle(""); setSubmissionSummary(""); setSubmissionUrl(""); setStatus("Public submission added."); })
          .catch(() => setStatus("Could not submit. Check the details."));
      }}>
        <h3>Submit a public release or paper</h3>
        <p>Use the original source URL. For an Issue, use Submit an issue in the Issues feed.</p>
        <select value={submissionKind} onChange={(e) => setSubmissionKind(e.target.value as "releases" | "papers")}>
          <option value="papers">Paper</option><option value="releases">Release</option></select>
        <label>Title <input required minLength={4} maxLength={200} value={submissionTitle} onChange={(e) => setSubmissionTitle(e.target.value)} /></label>
        <label>Summary <textarea required minLength={10} maxLength={2000} value={submissionSummary} onChange={(e) => setSubmissionSummary(e.target.value)} /></label>
        <label>Source URL <input required type="url" value={submissionUrl} onChange={(e) => setSubmissionUrl(e.target.value)} /></label>
        <button>Publish to feed</button>
      </form>
      <button onClick={() => void loadSubmissions()}>Manage my submissions</button>
      {submissions.map((s) => <div className="related-row" key={s.kind + s.id}>
        <span>{s.title} · {s.kind} · {s.visibility}</span>
        {s.kind === "issues" && <><select aria-label="Issue audience" value={s.visibility} onChange={(e) => {
          apiRequest(`/issues/${s.id}/visibility`, { method: "PATCH", body: JSON.stringify({ visibility: e.target.value }) })
            .then(() => void loadSubmissions()).catch(() => setStatus("Could not change audience."));
        }}><option value="public">Public</option><option value="unlisted">Unlisted</option><option value="private">Only me</option></select>
          {s.visibility === "unlisted" && <a href={`/?issue=${s.id}`}>Unlisted link</a>}</>}
        <button onClick={() => { if (window.confirm("Delete this submission?"))
          apiRequest(`/social/submissions/${s.kind}/${s.id}`, { method: "DELETE" })
            .then(() => void loadSubmissions()).catch(() => setStatus("Could not delete submission.")); }}>Delete</button>
      </div>)}
      <article className="social-card stack"><h3>Share feedback</h3>
        <select aria-label="Feedback category" value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="feedback">Feedback</option><option value="idea">Feature idea</option><option value="problem">Report a problem</option></select>
        <textarea value={feedback} onChange={(e) => setFeedback(e.target.value)} maxLength={2000} />
        {category === "feedback" && <label><input type="checkbox" checked={testimonial}
          onChange={(e) => setTestimonial(e.target.checked)} /> Allow this feedback to appear as an anonymous testimonial after review</label>}
        <button disabled={feedback.trim().length < 5} onClick={() => { apiRequest("/social/feedback", {
          method: "POST", body: JSON.stringify({ category, body: feedback, testimonial_consent: testimonial }),
        }).then(() => { setFeedback(""); setTestimonial(false); setStatus("Feedback sent."); }).catch(() => setStatus("Could not send feedback.")); }}>Send feedback</button>
      </article></>}
  </section>;
}
