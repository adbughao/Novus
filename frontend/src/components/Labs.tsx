import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { Avatar, type AvatarConfig } from "./Avatar";
import { AvatarBuilder } from "./AvatarBuilder";
import { LiveLab } from "./LiveLab";

interface Project { title: string; url: string }
interface Lab {
  username: string;
  rank_points: number;
  avatar?: Partial<AvatarConfig> | null;
  access: string;
  show_visitor_avatars: boolean;
  annotations_from?: string;
  skin_id: number | null;
  layout?: { projects?: Project[]; links?: Project[]; organizations?: string[]; decoration?: string } | null;
}
interface Note { id: number; hotspot: string; body: string; username: string | null; can_delete?: boolean }

function labBorderColor(skinId: number | null): string {
  if (skinId === 2) return "#FF2E93";
  if (skinId === 3) return "#39FF88";
  if (skinId === 4) return "#FFB547";
  if (skinId === 5) return "#A889FF";
  return "var(--cyan)";
}

function labBackgroundImage(decoration?: string): string | undefined {
  if (decoration === "grid") {
    return "linear-gradient(#263343 1px, transparent 1px), linear-gradient(90deg, #263343 1px, transparent 1px)";
  }
  if (decoration === "stars") {
    return "radial-gradient(#526477 1px, transparent 1px)";
  }
  return undefined;
}

export function Labs() {
  const [name, setName] = useState("");
  const [lab, setLab] = useState<Lab | null>(null);
  const [notes, setNotes] = useState<Note[]>([]);
  const [myUsername, setMyUsername] = useState("");
  const [myNotes, setMyNotes] = useState<Note[]>([]);
  const [showMyLive, setShowMyLive] = useState(false);
  const [note, setNote] = useState("");
  const [hotspot, setHotspot] = useState("Projects");
  const [access, setAccess] = useState("everyone");
  const [annotationsFrom, setAnnotationsFrom] = useState("everyone");
  const [visible, setVisible] = useState(true);
  const [skin, setSkin] = useState(1);
  const [myAvatar, setMyAvatar] = useState<Partial<AvatarConfig> | null>(null);
  const [rank, setRank] = useState(0);
  const [projects, setProjects] = useState<Project[]>([]);
  const [links, setLinks] = useState<Project[]>([]);
  const [organizations, setOrganizations] = useState("");
  const [decoration, setDecoration] = useState("plain");
  const [visits, setVisits] = useState<number | null>(null);
  const [status, setStatus] = useState("");
  const [settingsLoaded, setSettingsLoaded] = useState(false);
  const [invite, setInvite] = useState("");
  const [invites, setInvites] = useState<string[]>([]);

  async function loadInvites() {
    try { setInvites(await apiRequest<string[]>("/labs/me/invites")); } catch { /* Sign in first. */ }
  }

  async function loadMyNotes(username: string) {
    try {
      setMyNotes(await apiRequest<Note[]>(`/labs/${encodeURIComponent(username)}/annotations`));
    } catch { /* Ignore if unavailable. */ }
  }

  async function changeInvite(remove: boolean, username: string) {
    try {
      if (remove) await apiRequest(`/labs/me/invites/${encodeURIComponent(username)}`, { method: "DELETE" });
      else await apiRequest("/labs/me/invites", { method: "POST", body: JSON.stringify({ username }) });
      setInvite(""); setStatus(remove ? "Invite removed." : "Visitor invited."); await loadInvites();
    } catch { setStatus("Could not update the invite list."); }
  }

  useEffect(() => {
    let active = true;
    apiRequest<Partial<Lab>>("/labs/me").then((data) => {
      if (!active) return;
      setMyUsername(data.username ?? "");
      setAccess(data.access ?? "everyone");
      setAnnotationsFrom(data.annotations_from ?? "everyone");
      setVisible(data.show_visitor_avatars ?? true);
      setSkin(data.skin_id ?? 1);
      setMyAvatar(data.avatar ?? null);
      setRank(data.rank_points ?? 0);
      setProjects(data.layout?.projects ?? []);
      setLinks(data.layout?.links ?? []);
      setOrganizations((data.layout?.organizations ?? []).join(", "));
      setDecoration(data.layout?.decoration ?? "plain");
      if (data.username) void loadMyNotes(data.username);
      apiRequest<{ visits: number }[]>("/labs/me/visits").then((rows) => {
        if (active) setVisits(rows.reduce((sum, row) => sum + row.visits, 0));
      }).catch(() => {});
      setSettingsLoaded(true);
      void loadInvites();
    }).catch(() => {});
    return () => { active = false; };
  }, []);

  async function visit() {
    setStatus(""); setLab(null); setNotes([]);
    try {
      const path = `/labs/${encodeURIComponent(name.trim())}`;
      const data = await apiRequest<Lab>(path);
      setLab(data);
      setNotes(await apiRequest<Note[]>(path + "/annotations"));
    } catch { setStatus("Lab unavailable or access restricted."); }
  }

  async function save() {
    try {
      await apiRequest("/labs/me", {
        method: "PATCH",
        body: JSON.stringify({
          access,
          annotations_from: annotationsFrom,
          show_visitor_avatars: visible,
          skin_id: skin,
          layout: {
            projects,
            links,
            organizations: organizations.split(",").map((v) => v.trim()).filter(Boolean),
            decoration,
          },
        }),
      });
      setStatus("Lab settings saved.");
    } catch { setStatus("Could not save. Sign in first."); }
  }

  async function annotate() {
    if (!lab) return;
    try {
      await apiRequest(`/labs/${encodeURIComponent(lab.username)}/annotations`, {
        method: "POST", body: JSON.stringify({ hotspot, body: note }),
      });
      setNote("");
      setNotes(await apiRequest<Note[]>(`/labs/${encodeURIComponent(lab.username)}/annotations`));
      if (lab.username === myUsername) void loadMyNotes(myUsername);
    } catch { setStatus("Could not add annotation. Check sign-in, day-one link limits, and permissions."); }
  }

  async function deleteNote(ownerUsername: string, noteId: number) {
    if (!window.confirm("Delete this annotation?")) return;
    try {
      await apiRequest(`/labs/${encodeURIComponent(ownerUsername)}/annotations/${noteId}`, {
        method: "DELETE",
      });
      if (lab?.username === ownerUsername) {
        setNotes((old) => old.filter((n) => n.id !== noteId));
      }
      if (myUsername === ownerUsername) {
        setMyNotes((old) => old.filter((n) => n.id !== noteId));
      }
      setStatus("Annotation deleted.");
    } catch { setStatus("Could not delete this annotation."); }
  }

  const orgList = organizations.split(",").map((v) => v.trim()).filter(Boolean);

  return (
    <section className="stack">
      <h2 style={{ color: "var(--cyan)" }}>Labs</h2>
      <form className="search-row" onSubmit={(e) => { e.preventDefault(); void visit(); }}>
        <input aria-label="Lab username" placeholder="Visit a student's Lab by username" value={name} onChange={(e) => setName(e.target.value)} required />
        <button className="primary">Visit Lab</button>
      </form>

      {lab && (
        <article
          className="social-card stack"
          style={{
            backgroundColor: "var(--panel)",
            backgroundImage: labBackgroundImage(lab.layout?.decoration),
            backgroundSize: "24px 24px",
            border: `1px solid ${labBorderColor(lab.skin_id)}`,
          }}
        >
          <div className="post-heading">
            <Avatar avatar={lab.avatar} skin={lab.skin_id} size={56} />
            <div>
              <h3 style={{ margin: 0 }}>{lab.username}&apos;s Lab</h3>
              <small>Contribution points {lab.rank_points} · Room: {lab.layout?.decoration ?? "plain"}</small>
            </div>
          </div>
          <LiveLab key={lab.username} username={lab.username} />
          <h4>Projects</h4>
          {lab.layout?.projects?.map((p, i) => (
            <p key={i}>
              <a href={/^https?:\/\//i.test(p.url) ? p.url : undefined} target="_blank" rel="noreferrer">{p.title}</a>
            </p>
          ))}
          {!!lab.layout?.links?.length && (
            <>
              <h4>Links</h4>
              {lab.layout.links.map((p, i) => (
                <p key={i}><a href={/^https?:\/\//i.test(p.url) ? p.url : undefined} target="_blank" rel="noreferrer">{p.title}</a></p>
              ))}
            </>
          )}
          {!!lab.layout?.organizations?.length && <p>{lab.layout.organizations.join(", ")}</p>}
          <h4>Annotations</h4>
          {notes.length === 0 && <p><small>No annotations yet.</small></p>}
          {notes.map((n) => (
            <div key={n.id} className="related-row">
              <div className="section-heading">
                <span><strong>{n.hotspot}</strong> · {n.username ?? "Student"}</span>
                {n.can_delete && (
                  <button type="button" className="pill-btn" onClick={() => void deleteNote(lab.username, n.id)}>
                    Delete
                  </button>
                )}
              </div>
              <p style={{ margin: 0 }}>{n.body}</p>
            </div>
          ))}
          <form className="actions" onSubmit={(e) => { e.preventDefault(); void annotate(); }}>
            <select aria-label="Hotspot" value={hotspot} onChange={(e) => setHotspot(e.target.value)}>
              <option>Projects</option><option>Links</option><option>Badges</option>
            </select>
            <input aria-label="Annotation" placeholder="Leave an annotation" required maxLength={400} value={note} onChange={(e) => setNote(e.target.value)} />
            <button>Add annotation</button>
          </form>
        </article>
      )}

      <h3>My Lab settings &amp; live preview</h3>
      {visits !== null && <p>Anonymous visit count in the last 90 days: {visits}</p>}

      {settingsLoaded && (
        <details>
          <summary>Customize Novus character</summary>
          <div style={{ marginTop: "0.75rem" }}>
            <AvatarBuilder initial={myAvatar} onSaved={(av) => setMyAvatar(av)} />
          </div>
        </details>
      )}

      <div className="lab-editor-grid">
        <form onSubmit={(e) => { e.preventDefault(); void save(); }} className="social-card stack">
          <label>Access <select value={access} onChange={(e) => setAccess(e.target.value)}>
            <option value="everyone">Everyone</option>
            <option value="followers_squad">Squad and invited visitors</option>
            <option value="invite_only">Invite only</option>
          </select></label>
          <label>Annotations <select value={annotationsFrom} onChange={(e) => setAnnotationsFrom(e.target.value)}>
            <option value="everyone">Everyone with access</option>
            <option value="followers_squad">Squad and invited visitors</option>
            <option value="none">Disabled</option>
          </select></label>
          <label><input type="checkbox" checked={visible} onChange={(e) => setVisible(e.target.checked)} /> Show visitor avatars</label>
          <label>Skin <select value={skin} onChange={(e) => setSkin(Number(e.target.value))}>
            <option value={1}>Cyan</option>
            <option value={2} disabled={rank < 10}>Magenta · 10 points</option>
            <option value={3} disabled={rank < 40}>Green · 40 points</option>
            <option value={4} disabled={rank < 75}>Amber · 75 points</option>
            <option value={5} disabled={rank < 150}>Violet · 150 points</option>
          </select></label>
          <label>Decoration <select value={decoration} onChange={(e) => setDecoration(e.target.value)}>
            <option value="plain">Plain</option>
            <option value="grid">Grid</option>
            <option value="stars">Stars</option>
          </select></label>
          <label>Organizations (comma separated)<input value={organizations} onChange={(e) => setOrganizations(e.target.value)} /></label>
          <fieldset><legend>Portfolio links</legend>
            {links.map((p, i) => (
              <div key={i} className="actions" style={{ marginBottom: "0.4rem" }}>
                <input aria-label="Link title" placeholder="Title" required value={p.title} onChange={(e) => setLinks(links.map((v, j) => i === j ? { ...v, title: e.target.value } : v))} />
                <input aria-label="Link URL" placeholder="https://" type="url" required value={p.url} onChange={(e) => setLinks(links.map((v, j) => i === j ? { ...v, url: e.target.value } : v))} />
                <button type="button" onClick={() => setLinks(links.filter((_, j) => i !== j))}>Remove</button>
              </div>
            ))}
            <button type="button" disabled={links.length >= 8} onClick={() => setLinks([...links, { title: "", url: "" }])}>Add link</button>
          </fieldset>
          <fieldset><legend>Portfolio projects</legend>
            {projects.map((p, i) => (
              <div key={i} className="actions" style={{ marginBottom: "0.4rem" }}>
                <input aria-label="Project title" placeholder="Title" required value={p.title}
                  onChange={(e) => setProjects(projects.map((v, j) => j === i ? { ...v, title: e.target.value } : v))} />
                <input aria-label="Project URL" placeholder="https://" type="url" required value={p.url}
                  onChange={(e) => setProjects(projects.map((v, j) => j === i ? { ...v, url: e.target.value } : v))} />
                <button type="button" onClick={() => setProjects(projects.filter((_, j) => i !== j))}>Remove</button>
              </div>
            ))}
            <button type="button" disabled={projects.length >= 12}
              onClick={() => setProjects([...projects, { title: "", url: "" }])}>Add project</button>
          </fieldset>
          <button className="primary" disabled={!settingsLoaded}>Save settings</button>
          {!settingsLoaded && <p>Sign in to edit your Lab.</p>}
        </form>

        <aside
          className="social-card stack lab-preview-panel"
          aria-label="My Lab live preview"
          style={{
            backgroundColor: "var(--panel)",
            backgroundImage: labBackgroundImage(decoration),
            backgroundSize: "24px 24px",
            border: `1px solid ${labBorderColor(skin)}`,
          }}
        >
          <div className="section-heading">
            <span className="eyebrow">LIVE PREVIEW</span>
            <span className="tag-chip">{access.replace("_", " ")}</span>
          </div>
          <div className="post-heading">
            <Avatar avatar={myAvatar} skin={skin} size={64} />
            <div>
              <h4 style={{ margin: 0 }}>{myUsername ? `${myUsername}'s Lab` : "Your Lab"}</h4>
              <small>Contribution points {rank} · Decoration: {decoration}</small>
            </div>
          </div>
          <div>
            <strong>Projects</strong>
            {projects.filter((p) => p.title.trim()).length ? projects.filter((p) => p.title.trim()).map((p, i) => (
              <p key={i} style={{ margin: "0.2rem 0" }}>
                {/^https?:\/\//i.test(p.url)
                  ? <a href={p.url} target="_blank" rel="noreferrer">{p.title}</a>
                  : p.title}
              </p>
            )) : <p><small>Add projects on the left to preview them here.</small></p>}
          </div>
          {!!links.filter((p) => p.title.trim()).length && (
            <div>
              <strong>Links</strong>
              {links.filter((p) => p.title.trim()).map((p, i) => (
                <p key={i} style={{ margin: "0.2rem 0" }}>
                  {/^https?:\/\//i.test(p.url)
                    ? <a href={p.url} target="_blank" rel="noreferrer">{p.title}</a>
                    : p.title}
                </p>
              ))}
            </div>
          )}
          {!!orgList.length && (
            <div className="card-tags">
              {orgList.map((org) => <span key={org} className="tag-chip accent">{org}</span>)}
            </div>
          )}
          {settingsLoaded && myUsername && (
            <>
              <button type="button" className="pill-btn" onClick={() => setShowMyLive((v) => !v)}>
                {showMyLive ? "Hide live room" : "Preview live room"}
              </button>
              {showMyLive && <LiveLab key={`preview-${myUsername}`} username={myUsername} />}
              <div>
                <strong>Annotations on my Lab</strong>
                {myNotes.length === 0 && <p><small>No annotations yet.</small></p>}
                {myNotes.map((n) => (
                  <div key={n.id} className="related-row">
                    <div className="section-heading">
                      <span><strong>{n.hotspot}</strong> · {n.username ?? "Student"}</span>
                      {n.can_delete && (
                        <button type="button" className="pill-btn" onClick={() => void deleteNote(myUsername, n.id)}>
                          Delete
                        </button>
                      )}
                    </div>
                    <p style={{ margin: 0 }}>{n.body}</p>
                  </div>
                ))}
              </div>
            </>
          )}
        </aside>
      </div>

      {settingsLoaded && (
        <section className="social-card stack">
          <h3>Private Lab visitors</h3>
          <form className="actions" onSubmit={(e) => { e.preventDefault(); void changeInvite(false, invite.trim()); }}>
            <input aria-label="Visitor username" placeholder="Username" required value={invite} onChange={(e) => setInvite(e.target.value)} />
            <button>Grant access</button>
          </form>
          {invites.map((username) => (
            <p key={username} style={{ margin: 0 }}>
              {username} <button onClick={() => void changeInvite(true, username)}>Revoke</button>
            </p>
          ))}
        </section>
      )}
      {status && <p role="status">{status}</p>}
    </section>
  );
}
