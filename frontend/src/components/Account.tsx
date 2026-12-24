import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

interface User { username: string; email: string; role: string }

export function Account() {
  const [user, setUser] = useState<User | null>(null);
  const [register, setRegister] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [username, setUsername] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest<User>("/auth/me").then((u) => { if (active) setUser(u); }).catch(() => {});
    return () => { active = false; };
  }, []);

  async function submit() {
    setError("");
    try {
      const u = await apiRequest<User>(register ? "/auth/register" : "/auth/login", {
        method: "POST", body: JSON.stringify({ email, password, ...(register ? { username } : {}) }),
      });
      setUser(u);
      setPassword("");
    } catch {
      setError("Sign-in failed. Check your details. Registration may require a school email.");
    }
  }

  async function logout() {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
      setUser(null);
      setError("");
    } catch {
      setError("Could not sign out. Try again.");
    }
  }

  return <section>
    <h2 style={{ color: "var(--cyan)" }}>Account</h2>
    {user ? <><p>Signed in as {user.username}</p><button onClick={() => void logout()}>Sign out</button></> :
      <form onSubmit={(e) => { e.preventDefault(); void submit(); }}
        style={{ display: "grid", gap: "0.75rem", maxWidth: "420px" }}>
        {register && <label>Username<input required value={username} onChange={(e) => setUsername(e.target.value)} /></label>}
        <label>Email<input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label>Password<input type="password" autoComplete={register ? "new-password" : "current-password"} required
          value={password} onChange={(e) => setPassword(e.target.value)} /></label>
        <button>{register ? "Create account" : "Sign in"}</button>
        <button type="button" onClick={() => { setRegister(!register); setError(""); }}>
          {register ? "Have an account? Sign in" : "Create an account"}
        </button>
      </form>}
    {error && <p role="alert">{error}</p>}
  </section>;
}
