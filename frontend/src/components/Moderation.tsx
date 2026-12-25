import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

interface Report { id: number; target_type: string; target_id: number; reason: string; status: string }
interface Bot { user_id: string; username: string; paused: boolean }
interface Source { id: number; name: string; enabled: boolean; last_status: string | null }

export function Moderation() {
  const [reports, setReports] = useState<Report[]>([]);
  const [bots, setBots] = useState<Bot[]>([]);
  const [sources, setSources] = useState<Source[]>([]);
  const [error, setError] = useState("");
  async function load() {
    try {
      const [r, b, s] = await Promise.all([apiRequest<Report[]>("/admin/reports"),
        apiRequest<Bot[]>("/admin/bots"), apiRequest<Source[]>("/admin/sources")]);
      setReports(r); setBots(b); setSources(s); setError("");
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
    <h2>Moderation</h2>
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
    {sources.map((s) => <p key={s.id}>{s.name} · {s.last_status ?? "Never synced"}{" "}
      <button onClick={() => void toggleSource(s)}>{s.enabled ? "Disable" : "Enable"}</button></p>)}
  </section>;
}
