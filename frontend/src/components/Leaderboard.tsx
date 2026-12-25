import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

interface Ranking { username: string; rank_points: number }
export function Leaderboard() {
  const [visible, setVisible] = useState(false);
  const [rows, setRows] = useState<Ranking[]>([]);
  const [status, setStatus] = useState("");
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
    <label><input type="checkbox" checked={visible} onChange={(e) => void toggle(e.target.checked)} /> Show my username and points</label>
    {status && <p role="status">{status}</p>}
    <ol>{rows.map((row) => <li key={row.username}>{row.username} · {row.rank_points} points</li>)}</ol>
    {!rows.length && <p>No students have opted in yet.</p>}
  </section>;
}
