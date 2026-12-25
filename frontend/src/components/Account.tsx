import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { Avatar, type AvatarConfig } from "./Avatar";
import { AvatarBuilder } from "./AvatarBuilder";
import { Blocks } from "./Blocks";
import { Privacy } from "./Privacy";
import { PushSettings, removePushSubscription } from "./PushSettings";

interface User { username: string; email: string; role: string; verification_required?: boolean; avatar?: Partial<AvatarConfig> | null }

export function Account({ onAdmin, onProfile }: { onAdmin?: () => void; onProfile?: () => void }) {
  const [user, setUser] = useState<User | null>(null);
  const [register, setRegister] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [badges, setBadges] = useState<{ code: string; name: string }[]>([]);

  useEffect(() => {
    let active = true;
    apiRequest<User>("/auth/me").then((u) => { if (active) setUser(u); }).catch(() => {});
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!user) { setBadges([]); return; }
    let active = true;
    apiRequest<{ code: string; name: string }[]>("/auth/badges")
      .then((rows) => { if (active) setBadges(rows); }).catch(() => {});
    return () => { active = false; };
  }, [user]);

  async function submit() {
    setError("");
    setNotice("");
    try {
      const u = await apiRequest<User>(register ? "/auth/register" : "/auth/login", {
        method: "POST", body: JSON.stringify({ email, password, ...(register ? { username } : {}) }),
      });
      if (u.verification_required) {
        setNotice("Check your school email for the verification link, then sign in.");
        setRegister(false);
      } else { setUser(u); window.dispatchEvent(new Event("novus-session")); }
      setPassword("");
    } catch {
      setError("Sign-in failed. Check your details. Registration may require a school email.");
    }
  }

  async function resend() {
    setError(""); setNotice("");
    try {
      await apiRequest("/auth/resend-verification", { method: "POST", body: JSON.stringify({ email }) });
      setNotice("If the account needs verification, an email was sent.");
    } catch { setError("Could not send verification email."); }
  }

  async function logout() {
    try {
      await removePushSubscription().catch(() => {});
      await apiRequest("/auth/logout", { method: "POST" });
      setUser(null);
      window.dispatchEvent(new Event("novus-session"));
      setError("");
    } catch {
      setError("Could not sign out. Try again.");
    }
  }

  return <section>
    <h2 style={{ color: "var(--cyan)" }}>Account</h2>
    {user ? <><div className="social-card stack" style={{ marginBottom: "1rem" }}>
      <div className="post-heading">
        <Avatar avatar={user.avatar} size={64} label={`${user.username}'s character`} />
        <div><h3 style={{ margin: 0 }}>@{user.username}</h3><small>{user.role}</small></div>
      </div>
      <div className="actions">
        <button className="primary" onClick={onProfile}>View my social profile</button>
        {user.role === "admin" && <button onClick={onAdmin}>Open admin dashboard</button>}
      </div>
      <details>
        <summary>Customize cyberpunk pixel character</summary>
        <div style={{ marginTop: "0.75rem" }}>
          <AvatarBuilder initial={user.avatar} onSaved={(av) => setUser({ ...user, avatar: av })} />
        </div>
      </details>
    </div>
      <h3>Badges</h3>{badges.length ? badges.map((b) => <span key={b.code}>[{b.name}] </span>) : <p>No badges yet.</p>}
      <Blocks />
      <PushSettings />
      <Privacy key={user.username} username={user.username}
        onChange={(name) => setUser({ ...user, username: name })} onDelete={() => setUser(null)} />
      <button onClick={() => void logout()}>Sign out</button></> :
      <form onSubmit={(e) => { e.preventDefault(); void submit(); }}
        style={{ display: "grid", gap: "0.75rem", maxWidth: "420px" }}>
        {register && <label>Username<input required value={username} onChange={(e) => setUsername(e.target.value)} /></label>}
        <label>Email<input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label>Password<input type="password" autoComplete={register ? "new-password" : "current-password"} required
          value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        {register && <p>Review the <a href="/privacy.html" target="_blank" rel="noreferrer">privacy policy</a> before creating an account.</p>}
        <button>{register ? "Create account" : "Sign in"}</button>
        <button type="button" onClick={() => { setRegister(!register); setError(""); }}>
          {register ? "Have an account? Sign in" : "Create an account"}
        </button>
        {!register && <button type="button" disabled={!email} onClick={() => void resend()}>Resend verification email</button>}
      </form>}
    {error && <p role="alert">{error}</p>}
    {notice && <p role="status">{notice}</p>}
  </section>;
}
