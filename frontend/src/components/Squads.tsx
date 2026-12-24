import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

interface Squad { id: number; name: string; owner_id: string }
interface Invite { id: number; name: string }
interface SquadList { squads: Squad[]; invites: Invite[] }

export function Squads() {
  const [data, setData] = useState<SquadList | null>(null);
  const [name, setName] = useState("");
  const [username, setUsername] = useState("");
  const [selected, setSelected] = useState("");
  const [error, setError] = useState("");
  async function load() {
    try { setData(await apiRequest<SquadList>("/squads")); setError(""); }
    catch { setError("Sign in to manage squads."); }
  }
  useEffect(() => { void load(); }, []);
  async function create() {
    try {
      await apiRequest("/squads", { method: "POST", body: JSON.stringify({ name }) });
      setName(""); await load();
    } catch { setError("Could not create squad."); }
  }
  async function invite() {
    try {
      await apiRequest(`/squads/${selected}/invites`, { method: "POST", body: JSON.stringify({ username }) });
      setUsername(""); setError("Invitation sent.");
    } catch { setError("Could not invite student. Squad owner access is required."); }
  }
  async function respond(id: number, accept: boolean) {
    try {
      await apiRequest(`/squads/invites/${id}/respond`, { method: "POST", body: JSON.stringify({ accept }) });
      await load();
    } catch { setError("Could not respond to invitation."); }
  }
  return <section>
    <h2>Squads</h2>
    {error && <p role="status">{error}</p>}
    <h3>My squads</h3>
    {data?.squads.map((s) => <p key={s.id}>{s.name} <button onClick={() => setSelected(String(s.id))}>Select</button></p>)}
    <form onSubmit={(e) => { e.preventDefault(); void create(); }}>
      <input aria-label="Squad name" required minLength={2} maxLength={80} value={name} onChange={(e) => setName(e.target.value)} />
      <button>Create squad</button>
    </form>
    {selected && <form onSubmit={(e) => { e.preventDefault(); void invite(); }}>
      <p>Invite to squad #{selected}</p>
      <input aria-label="Student username" required value={username} onChange={(e) => setUsername(e.target.value)} />
      <button>Send invite</button>
    </form>}
    <h3>Invitations</h3>
    {data?.invites.map((i) => <p key={i.id}>{i.name}{" "}
      <button onClick={() => void respond(i.id, true)}>Accept</button>{" "}
      <button onClick={() => void respond(i.id, false)}>Decline</button></p>)}
  </section>;
}
