import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

interface Institution { id: number; name: string; email_domain: string }
interface Paper { id: number; title: string; access_level: string }
interface Dashboard { institution: Institution; members: number; papers: Paper[] }

export function Institutions() {
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [name, setName] = useState("");
  const [domain, setDomain] = useState("");
  const [username, setUsername] = useState("");
  const [id, setId] = useState("");
  const [status, setStatus] = useState("");
  const [platformAdmin, setPlatformAdmin] = useState(false);
  async function load() {
    try { setDashboard(await apiRequest<Dashboard>("/institutions/me")); } catch { /* Not an institution admin. */ }
    try {
      setInstitutions(await apiRequest<Institution[]>("/institutions")); setPlatformAdmin(true);
    } catch { /* Not a platform admin. */ }
  }
  useEffect(() => { void load(); }, []);
  async function create() {
    try {
      await apiRequest("/admin/institutions", { method: "POST", body: JSON.stringify({ name, email_domain: domain }) });
      setName(""); setDomain(""); setStatus("Institution created."); await load();
    } catch { setStatus("Could not create institution."); }
  }
  async function assign(enabled: boolean) {
    try {
      await apiRequest(`/institutions/${id}/admins`, { method: "POST", body: JSON.stringify({ username, enabled }) });
      setStatus("Role updated.");
    } catch { setStatus("A verified member of that institution is required."); }
  }
  async function access(paper: Paper, level: string) {
    try {
      await apiRequest(`/institutions/me/papers/${paper.id}`, { method: "PATCH", body: JSON.stringify({ access_level: level }) });
      await load(); setStatus("Access updated.");
    } catch { setStatus("Could not update access."); }
  }
  return <section><h2>Institution management</h2>
    {platformAdmin && <>
      <form onSubmit={(e) => { e.preventDefault(); void create(); }}>
        <label>Name<input required value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label>Email domain<input required value={domain} onChange={(e) => setDomain(e.target.value)} /></label>
        <button>Create institution</button>
      </form>
      <ul>{institutions.map((i) => <li key={i.id}>#{i.id} {i.name} · {i.email_domain}</li>)}</ul>
      <label>Institution<select value={id} onChange={(e) => setId(e.target.value)}>
        <option value="">Select</option>{institutions.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
      </select></label>
      <label>Verified username<input value={username} onChange={(e) => setUsername(e.target.value)} /></label>
      <button disabled={!id || !username} onClick={() => void assign(true)}>Grant admin</button>
      <button disabled={!id || !username} onClick={() => void assign(false)}>Revoke admin</button>
    </>}
    {dashboard && <>
      <h3>{dashboard.institution.name}</h3><p>{dashboard.members} members</p>
      {dashboard.papers.map((p) => <p key={p.id}>{p.title}{" "}
        <select aria-label={`Access for ${p.title}`} value={p.access_level} onChange={(e) => void access(p, e.target.value)}>
          <option value="public">Public</option><option value="campus_only">Campus only</option><option value="restricted">Restricted</option>
        </select></p>)}
    </>}
    {!platformAdmin && !dashboard && <p>Institution administrator access is required.</p>}
    {status && <p role="status">{status}</p>}
  </section>;
}
