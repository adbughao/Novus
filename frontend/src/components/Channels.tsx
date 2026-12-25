import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { usePresence } from "../hooks/usePresence";
import { Avatar } from "./Avatar";

interface Channel { id: number; name: string; topic: string | null; hall_enabled: boolean; chat_enabled: boolean; slow_mode_seconds: number; retention_days: number; is_private: boolean }
interface Message { id: number; body: string; author_id: string | null; created_at: string }
interface Post { id: number; body: string; username: string | null; is_bot: boolean }

function Workshop({ id }: { id: number }) {
  const [invisible, setInvisible] = useState(false);
  const people = usePresence(id, invisible);
  return <section>
    <h3>Workshop Hall</h3>
    <label><input type="checkbox" checked={invisible} onChange={(e) => setInvisible(e.target.checked)} /> Invisible mode</label>
    <div style={{ display: "grid", gridTemplateColumns: "repeat(5, minmax(0, 1fr))", gap: "0.4rem" }}>
      {Array.from({ length: 20 }, (_, i) => {
        const p = people.find((person) => person.seat === i + 1);
        return <div key={i} style={{ background: "var(--panel)", border: "1px solid var(--border)", textAlign: "center", minHeight: 70 }}>
          {p ? <><Avatar avatar={p.avatar} skin={p.skin_id} size={40} /><div style={{ overflowWrap: "anywhere" }}>{p.username}</div></> :
            <small>Seat {i + 1}</small>}
        </div>;
      })}
    </div>
    {people.some((p) => !p.seat) && <p>Additional visitors: {people.filter((p) => !p.seat).map((p) => p.username).join(", ")}</p>}
    {!people.length && <p>No visible visitors yet.</p>}
  </section>;
}

function ChannelRoom({ channel }: { channel: Channel }) {
  const [hall, setHall] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [body, setBody] = useState("");
  const [error, setError] = useState("");
  const [posts, setPosts] = useState<Post[]>([]);
  const [post, setPost] = useState("");
  const [invite, setInvite] = useState("");
  const [inviteStatus, setInviteStatus] = useState("");
  const [action, setAction] = useState("mute");
  const [chatEnabled, setChatEnabled] = useState(channel.chat_enabled);
  const [hallEnabled, setHallEnabled] = useState(channel.hall_enabled);
  const [slow, setSlow] = useState(channel.slow_mode_seconds || 0);
  const [retention, setRetention] = useState(channel.retention_days || 30);
  const [username, setUsername] = useState("");
  useEffect(() => {
    apiRequest<{ username: string }>("/auth/me").then((u) => setUsername(u.username)).catch(() => {});
  }, []);
  async function convertPost(p: Post) {
    const title = window.prompt("Public issue title", p.body.slice(0, 100));
    if (!title || !window.confirm("Publish this text as an anonymous public issue? Review it for personal information first.")) return;
    const body = window.prompt("Public issue text", p.body);
    if (!body) return;
    try {
      await apiRequest(`/channels/${channel.id}/posts/${p.id}/issue`, {
        method: "POST", body: JSON.stringify({ title, body, consent: true }),
      });
      setError("Anonymous issue published.");
    } catch { setError("Could not convert this post. Check the title and permissions."); }
  }
  async function saveSettings() {
    try {
      await apiRequest(`/channels/${channel.id}/settings`, { method: "PATCH",
        body: JSON.stringify({ chat_enabled: chatEnabled, hall_enabled: hallEnabled, slow_mode_seconds: slow, retention_days: retention }) });
      setInviteStatus("Channel settings saved. Reopen the channel to refresh.");
    } catch { setInviteStatus("Could not save settings. Channel owner access is required."); }
  }
  async function deleteMessage(id: number) {
    try {
      await apiRequest(`/channels/${channel.id}/messages/${id}`, { method: "DELETE" });
      setMessages((old) => old.filter((m) => m.id !== id));
    } catch { setInviteStatus("Could not delete message. Channel owner access is required."); }
  }
  async function moderate() {
    try {
      await apiRequest(`/channels/${channel.id}/moderation`, {
        method: "PATCH", body: JSON.stringify({ username: invite.trim(), action }),
      });
      setInvite(""); setInviteStatus("Member updated.");
    } catch { setInviteStatus("Could not update member. Owner access is required."); }
  }
  async function inviteMember() {
    try {
      await apiRequest(`/channels/${channel.id}/members`, {
        method: "POST", body: JSON.stringify({ username: invite.trim() }),
      });
      setInvite(""); setInviteStatus("Member added.");
    } catch { setInviteStatus("Could not add member. Channel owner access is required."); }
  }
  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const data = await apiRequest<Post[]>(`/channels/${channel.id}/posts`);
        if (active) setPosts(data);
      } catch { if (active) setError("Could not load discussion."); }
    };
    void load();
    const timer = window.setInterval(load, 15000);
    return () => { active = false; window.clearInterval(timer); };
  }, [channel.id]);

  async function publish() {
    if (!post.trim()) return;
    try {
      const result = await apiRequest<{ id: number }>(`/channels/${channel.id}/posts`, {
        method: "POST", body: JSON.stringify({ body: post.trim() }),
      });
      setPosts((old) => [{ id: result.id, body: post.trim(), username: "You", is_bot: false }, ...old]);
      setPost(""); setError("");
    } catch { setError("Could not publish discussion."); }
  }
  useEffect(() => {
    let active = true;
    const load = async () => {
      try {
        const data = await apiRequest<Message[]>(`/channels/${channel.id}/messages?limit=100`);
        if (active) { setMessages(data); setError(""); }
      } catch { if (active) setError("Could not load chat."); }
    };
    void load();
    const timer = window.setInterval(load, 5000);
    return () => { active = false; window.clearInterval(timer); };
  }, [channel.id]);

  async function send() {
    if (!body.trim()) return;
    try {
      const msg = await apiRequest<Message>(`/channels/${channel.id}/messages`, {
        method: "POST", body: JSON.stringify({ body: body.trim() }),
      });
      setMessages((old) => [...old.filter((m) => m.id !== msg.id), msg]);
      setBody(""); setError("");
    } catch { setError("Could not send message. Check channel permissions."); }
  }
  return <section>
    <h3>{channel.name}</h3><p>{channel.topic}</p>
    <details><summary>Member management</summary>
      <label><input type="checkbox" checked={chatEnabled} onChange={(e) => setChatEnabled(e.target.checked)} /> Enable chat</label>
      <label><input type="checkbox" checked={hallEnabled} onChange={(e) => setHallEnabled(e.target.checked)} /> Enable Hall</label>
      <label>Slow mode in seconds<input type="number" min={0} max={3600} value={slow} onChange={(e) => setSlow(Number(e.target.value))} /></label>
      <label>Chat retention days<input type="number" min={1} max={30} value={retention} onChange={(e) => setRetention(Number(e.target.value))} /></label>
      <button onClick={() => void saveSettings()}>Save channel settings</button>
      <form onSubmit={(e) => { e.preventDefault(); void inviteMember(); }}>
        <input aria-label="Student username" required value={invite} onChange={(e) => setInvite(e.target.value)} />
        <button>Add member</button>
      </form>
      <select aria-label="Moderation action" value={action} onChange={(e) => setAction(e.target.value)}>
        <option value="mute">Mute for one hour</option><option value="kick">Kick</option>
        <option value="ban">Ban</option><option value="restore">Restore</option>
        <option value="moderator">Appoint moderator</option><option value="member">Remove moderator role</option>
      </select>
      <button disabled={!invite.trim()} onClick={() => void moderate()}>Apply action to username</button>
      {inviteStatus && <p role="status">{inviteStatus}</p>}
    </details>
    {channel.hall_enabled && <label><input type="checkbox" checked={hall} onChange={(e) => setHall(e.target.checked)} /> Show Workshop Hall</label>}
    {hall && <Workshop id={channel.id} />}
    <h4>Discussion feed</h4>
    <form onSubmit={(e) => { e.preventDefault(); void publish(); }}>
      <input aria-label="Discussion post" maxLength={1000} value={post} onChange={(e) => setPost(e.target.value)} />
      <button>Publish</button>
    </form>
    {posts.map((p) => <article key={p.id}><strong>{p.is_bot ? "[BOT] " : ""}{p.username ?? "Anonymous"}</strong>
      <p style={{ whiteSpace: "pre-wrap" }}>{p.body}</p>
      {!channel.is_private && username && p.username === username && <button onClick={() => void convertPost(p)}>Publish anonymously as issue</button>}
    </article>)}
    <h4>Group chat</h4>
    <div style={{ maxHeight: "24rem", overflowY: "auto" }}>
      {messages.map((m) => <p key={m.id}><small>{m.author_id?.slice(0, 8) ?? "Former member"} · {new Date(m.created_at).toLocaleString()}</small><br />{m.body}{" "}
        <button onClick={() => void deleteMessage(m.id)}>Remove</button></p>)}
    </div>
    {channel.chat_enabled && <form onSubmit={(e) => { e.preventDefault(); void send(); }}>
      <input aria-label="Message" maxLength={1000} value={body} onChange={(e) => setBody(e.target.value)} />
      <button>Send</button>
    </form>}
    {error && <p role="alert">{error}</p>}
  </section>;
}

export function Channels() {
  const [channels, setChannels] = useState<Channel[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [topic, setTopic] = useState("");
  const [privateChannel, setPrivate] = useState(false);
  const [error, setError] = useState("");
  async function load() {
    try { setChannels(await apiRequest<Channel[]>("/channels")); setError(""); }
    catch { setError("Sign in to view channels, or check the API."); }
  }
  useEffect(() => { void load(); }, []);
  async function create() {
    try {
      const c = await apiRequest<Channel>("/channels", { method: "POST",
        body: JSON.stringify({ name, topic, is_private: privateChannel }) });
      setName(""); setTopic(""); setSelected(c.id); await load();
    } catch { setError("Could not create channel. Sign in and check the details."); }
  }
  const room = channels.find((c) => c.id === selected);
  return <section>
    <h2 style={{ color: "var(--cyan)" }}>Channels</h2>
    {error && <p role="alert">{error}</p>}
    <ul>{channels.map((c) => <li key={c.id}><button onClick={() => setSelected(c.id)}>{c.name}</button></li>)}</ul>
    {room && <ChannelRoom key={room.id} channel={room} />}
    <h3>Create channel</h3>
    <form onSubmit={(e) => { e.preventDefault(); void create(); }} style={{ display: "grid", gap: "0.5rem", maxWidth: 420 }}>
      <label>Name<input required minLength={2} maxLength={64} value={name} onChange={(e) => setName(e.target.value)} /></label>
      <label>Topic<input value={topic} onChange={(e) => setTopic(e.target.value)} /></label>
      <label><input type="checkbox" checked={privateChannel} onChange={(e) => setPrivate(e.target.checked)} /> Private</label>
      <button>Create</button>
    </form>
  </section>;
}
