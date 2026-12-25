import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

interface Report { id: number; target_type: string; target_id: number; reason: string; status: string }
interface Bot { user_id: string; username: string; paused: boolean }
interface Source { id: number; name: string; adapter?: string; enabled: boolean; last_status: string | null }
interface Overview { issues: number; releases: number; papers: number; proposals: number; students: number; banned: number; open_reports: number; enabled_sources: number }

export function Moderation() {
  const [reports, setReports] = useState<Report[]>([]);
  const [bots, setBots] = useState<Bot[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [error, setError] = useState("");
  const [users, setUsers] = useState<{ id: string; username: string; banned: boolean; role: string }[]>([]);
  const [feedback, setFeedback] = useState<{ id: number; category: string; body: string;
    testimonial_consent: boolean; testimonial_approved: boolean }[]>([]);
  const [enabled, setEnabled] = useState(true);
  const [sourceName, setSourceName] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [sourceKind, setSourceKind] = useState("issue");
  async function load() {
    try {
      const [r, b, s, ov] = await Promise.all([apiRequest<Report[]>("/admin/reports"),
        apiRequest<Bot[]>("/admin/bots"), apiRequest<Source[]>("/admin/sources"),
        apiRequest<Overview>("/admin/overview")]);
      setReports(r); setBots(b); setSources(s); setOverview(ov); setError("");
      const [u, f, top] = await Promise.all([apiRequest<typeof users>("/admin/users"),
        apiRequest<typeof feedback>("/admin/feedback"), apiRequest<{ enabled: boolean }>("/discovery/top")]);
      setUsers(u); setFeedback(f); setEnabled(top.enabled);
    } catch { setError("Admin access is required."); }
  }
  useEffect(() => { void load(); }, []);
  async function resolve(id: number, status: string) {
    try {
      await apiRequest(`/admin/reports/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
      await load();
    } catch { setError("Could not update report."); }
  }
  async function toggle(bot: Bot) {
    try {
      await apiRequest(`/admin/bots/${bot.user_id}/${bot.paused ? "resume" : "pause"}`, { method: "POST" });
      await load();
    } catch { setError("Could not update bot."); }
  }
  async function toggleSource(source: Source) {
    try {
      await apiRequest(`/admin/sources/${source.id}`, {
        method: "PATCH", body: JSON.stringify({ enabled: !source.enabled }),
      });
      await load();
    } catch { setError("Could not update source."); }
  }
  async function clearBot(bot: Bot) {
    if (!window.confirm("Delete all posts from this bot?")) return;
    try {
      await apiRequest(`/admin/bots/${bot.user_id}/posts`, { method: "DELETE" });
      await load();
    } catch { setError("Could not delete bot posts."); }
  }
  return <section>
    <h2>Admin dashboard</h2>
    <p>Access is restricted to platform administrators.</p>
    {overview && <div className="stat-grid" aria-label="Platform overview">
      <div className="stat-card"><strong>{overview.issues}</strong><span>Issues</span></div>
      <div className="stat-card"><strong>{overview.releases}</strong><span>Releases</span></div>
      <div className="stat-card"><strong>{overview.papers}</strong><span>Papers</span></div>
      <div className="stat-card"><strong>{overview.proposals}</strong><span>Proposals</span></div>
      <div className="stat-card"><strong>{overview.students}</strong><span>Students</span></div>
      <div className="stat-card"><strong>{overview.banned}</strong><span>Banned</span></div>
      <div className="stat-card"><strong>{overview.open_reports}</strong><span>Open reports</span></div>
      <div className="stat-card"><strong>{overview.enabled_sources}</strong><span>Active sources</span></div>
    </div>}
    {error && <p role="alert">{error}</p>}
    <h3>Report queue</h3>
    {reports.map((r) => <article key={r.id}>
      <p>#{r.id} · {r.target_type} #{r.target_id} · {r.status}</p><p>{r.reason}</p>
      {r.status === "open" && <><button onClick={() => void resolve(r.id, "resolved")}>Resolve</button>
        <button onClick={() => void resolve(r.id, "dismissed")}>Dismiss</button></>}
    </article>)}
    <h3>Bots</h3>
    {bots.map((b) => <p key={b.user_id}>{b.username} · {b.paused ? "Paused" : "Active"}{" "}
      <button onClick={() => void toggle(b)}>{b.paused ? "Resume" : "Pause"}</button>{" "}
      <button onClick={() => void clearBot(b)}>Delete bot posts</button></p>)}
    <h3>Crawler sources</h3>
    <p><small>If GitHub sources show 403 rate limit exceeded, add an optional GITHUB_TOKEN in .env.</small></p>
    {sources.map((s) => <p key={s.id}>{s.name} · {s.last_status ?? "Never synced"}{" "}
      <button onClick={() => void toggleSource(s)}>{s.enabled ? "Disable" : "Enable"}</button>{" "}
      {s.adapter === "managed_rss" && <button onClick={() => {
        if (!window.confirm(`Remove source ${s.name}?`)) return;
        apiRequest(`/admin/sources/${s.id}`, { method: "DELETE" })
          .then(() => void load()).catch(() => setError("Could not remove source."));
      }}>Remove</button>}</p>)}
    <form className="stack social-card" onSubmit={(e) => {
      e.preventDefault();
      apiRequest("/admin/sources", { method: "POST", body: JSON.stringify({
        name: sourceName, url: sourceUrl, kind: sourceKind,
      }) }).then(() => { setSourceName(""); setSourceUrl(""); void load(); })
        .catch(() => setError("Could not add source. Use a unique name and public HTTPS RSS URL."));
    }}>
      <h3>Add RSS source</h3>
      <label>Name <input required pattern="[a-z0-9_]+" value={sourceName} onChange={(e) => setSourceName(e.target.value)} /></label>
      <label>HTTPS URL <input required type="url" value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} /></label>
      <label>Content type <select value={sourceKind} onChange={(e) => setSourceKind(e.target.value)}>
        <option>issue</option><option>release</option><option>paper</option></select></label>
      <button>Add source</button>
    </form>
    <h3>Accounts</h3>
    {users.filter((u) => u.role === "student").map((u) => <p key={u.id}>{u.username} · {u.banned ? "Banned" : "Active"}{" "}
      <button onClick={() => { apiRequest(`/admin/users/${u.id}`, { method: "PATCH", body: JSON.stringify({ enabled: u.banned }) })
        .then(() => void load()).catch(() => setError("Could not update account.")); }}>{u.banned ? "Unban" : "Ban"}</button>{" "}
      <button onClick={() => { if (window.confirm(`Remove ${u.username}'s account permanently?`))
        apiRequest(`/admin/users/${u.id}`, { method: "DELETE" }).then(() => void load())
          .catch(() => setError("Could not remove account.")); }}>Remove account</button></p>)}
    <h3>Leaderboard</h3>
    <button onClick={() => { apiRequest("/discovery/top", { method: "PATCH", body: JSON.stringify({ enabled: !enabled }) })
      .then(() => void load()).catch(() => setError("Could not update leaderboard.")); }}>
      {enabled ? "Disable" : "Enable"} trending</button>
    <h3>Student feedback</h3>
    {feedback.map((f) => <article className="social-card" key={f.id}><small>{f.category}</small><p>{f.body}</p>
      {f.testimonial_consent && <button onClick={() => { apiRequest(`/admin/feedback/${f.id}/testimonial`, {
        method: "PATCH", body: JSON.stringify({ enabled: !f.testimonial_approved }),
      }).then(() => void load()).catch(() => setError("Could not update testimonial.")); }}>
        {f.testimonial_approved ? "Unpublish testimonial" : "Approve testimonial"}</button>}</article>)}
  </section>;
}
