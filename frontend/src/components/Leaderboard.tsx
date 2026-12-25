import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { Avatar, type AvatarConfig } from "./Avatar";

interface Ranking { username: string; rank_points: number }
export function Leaderboard() {
  const [visible, setVisible] = useState(false);
  const [rows, setRows] = useState<Ranking[]>([]);
  const [status, setStatus] = useState("");
  const [period, setPeriod] = useState("week");
  const [kind, setKind] = useState("all");
  const [trending, setTrending] = useState<{ enabled: boolean; items: { kind: string; id: number; title: string; score: number }[];
    accounts: { username: string; score: number; avatar?: Partial<AvatarConfig> | null }[] } | null>(null);
  useEffect(() => {
    apiRequest<typeof trending>(`/discovery/top?period=${period}`).then(setTrending)
      .catch(() => setStatus("Could not load trending items."));
  }, [period]);
  async function load() {
    try {
      const data = await apiRequest<{ visible: boolean; rankings: Ranking[] }>("/leaderboard");
      setVisible(data.visible); setRows(data.rankings);
    } catch { setStatus("Sign in to view the leaderboard."); }
  }
  useEffect(() => { void load(); }, []);
  async function toggle(value: boolean) {
    try {
      await apiRequest("/leaderboard", { method: "PATCH", body: JSON.stringify({ visible: value }) });
      setStatus(""); await load();
    } catch { setStatus("Could not update visibility."); }
  }
  return <section><h2>Leaderboard</h2>
    <div className="actions">
      <label>Period <select value={period} onChange={(e) => setPeriod(e.target.value)}>
        <option value="day">Last 24 hours</option><option value="week">Last 7 days</option>
        <option value="month">Last 30 days</option></select></label>
      <label>Content <select value={kind} onChange={(e) => setKind(e.target.value)}>
        {["all","issues","releases","papers","proposals","posts","accounts"].map((k) => <option key={k}>{k}</option>)}
      </select></label>
    </div>
    {trending?.enabled === false ? <p>Trending is disabled by the administrator.</p> : <>
      <p>Ranked by recorded likes, reactions, saves and bookmarks in the selected period.</p>
      <ol>{trending?.items.filter((i) => kind === "all" || i.kind === kind).map((i) =>
        <li key={i.kind + i.id}>{i.title} · {i.kind} · {i.score}</li>)}</ol>
      {(kind === "all" || kind === "accounts") && <><h3>Active contributors</h3><div className="stack" style={{ gap: "0.4rem" }}>
        {trending?.accounts.map((a) => <div key={a.username} className="leader-account-btn">
          <span className="leader-left"><Avatar avatar={a.avatar} size={28} /><span>@{a.username}</span></span>
          <small>{a.score} actions</small></div>)}</div></>}
    </>}
    <h3>All-time student rank</h3>
    <label><input type="checkbox" checked={visible} onChange={(e) => void toggle(e.target.checked)} /> Show my username and points</label>
    {status && <p role="status">{status}</p>}
    <ol>{rows.map((row) => <li key={row.username}>{row.username} · {row.rank_points} points</li>)}</ol>
    {!rows.length && <p>No students have opted in yet.</p>}
  </section>;
}
