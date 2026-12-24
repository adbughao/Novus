import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export function Blocks() {
  const [name, setName] = useState("");
  const [names, setNames] = useState<string[]>([]);
  const [status, setStatus] = useState("");
  useEffect(() => { apiRequest<string[]>("/blocks").then(setNames).catch(() => {}); }, []);
  async function change(username: string, remove: boolean) {
    try {
      if (remove) await apiRequest(`/blocks/${encodeURIComponent(username)}`, { method: "DELETE" });
      else await apiRequest("/blocks", { method: "POST", body: JSON.stringify({ username }) });
      setNames(await apiRequest<string[]>("/blocks"));
      setName(""); setStatus(remove ? "Student unblocked." : "Student blocked.");
    } catch { setStatus("Could not update blocked students."); }
  }
  return <section>
    <h3>Blocked students</h3>
    <form onSubmit={(e) => { e.preventDefault(); void change(name.trim(), false); }}>
      <input aria-label="Student username to block" required value={name} onChange={(e) => setName(e.target.value)} />
      <button>Block</button>
    </form>
    {names.map((username) => <p key={username}>{username} <button onClick={() => void change(username, true)}>Unblock</button></p>)}
    {status && <p role="status">{status}</p>}
  </section>;
}
