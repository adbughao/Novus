import { useState } from "react";
import { apiRequest } from "../api/client";

export function Privacy({ username, onChange, onDelete }: {
  username: string; onChange: (name: string) => void; onDelete: () => void;
}) {
  const [name, setName] = useState(username);
  const [status, setStatus] = useState("");
  async function save() {
    try {
      await apiRequest("/privacy/profile", { method: "PATCH", body: JSON.stringify({ username: name }) });
      onChange(name); setStatus("Profile updated.");
    } catch { setStatus("Could not update username."); }
  }
  async function download() {
    try {
      const data = await apiRequest<unknown>("/privacy/export");
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const link = document.createElement("a");
      link.href = url; link.download = "novus-data.json"; link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      setStatus("Data export prepared.");
    } catch { setStatus("Could not export data."); }
  }
  async function remove() {
    if (!window.confirm("Delete your account? This cannot be undone.")) return;
    const password = window.prompt("Enter your password to delete your account.");
    if (!password) return;
    try {
      await apiRequest("/privacy/account", { method: "DELETE", body: JSON.stringify({ password }) });
      onDelete();
    } catch { setStatus("Could not delete account. Check your password."); }
  }
  return <section>
    <h3>Privacy and account data</h3>
    <form onSubmit={(e) => { e.preventDefault(); void save(); }}>
      <label>Username<input required minLength={3} maxLength={50} value={name} onChange={(e) => setName(e.target.value)} /></label>
      <button>Update username</button>
    </form>
    <button onClick={() => void download()}>Export my data</button>{" "}
    <button onClick={() => void remove()}>Delete account</button>
    {status && <p role="status">{status}</p>}
  </section>;
}
