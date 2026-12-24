import { useState } from "react";
import { apiRequest } from "../api/client";
import type { IssueItem } from "./IssueCard";

export function SubmitIssue({ onCreated }: { onCreated: (issue: IssueItem) => void }) {
  const [title, setTitle] = useState("");
  const [pain, setPain] = useState("");
  const [domain, setDomain] = useState("software");
  const [source, setSource] = useState("");
  const [anonymous, setAnonymous] = useState(false);
  const [status, setStatus] = useState("");
  async function submit() {
    try {
      const issue = await apiRequest<IssueItem>("/issues", { method: "POST", body: JSON.stringify({
        title, pain_point: pain, domain, is_anonymous: anonymous, ...(source ? { source_url: source } : {}),
      }) });
      onCreated(issue); setTitle(""); setPain(""); setSource(""); setStatus("Issue submitted.");
    } catch { setStatus("Could not submit. Sign in and check for an existing issue with this title."); }
  }
  return <details><summary>Submit an issue</summary>
    <form onSubmit={(e) => { e.preventDefault(); void submit(); }} style={{ display: "grid", gap: "0.5rem", maxWidth: 500 }}>
      <label>Title<input required minLength={4} maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} /></label>
      <label>Problem<textarea maxLength={500} value={pain} onChange={(e) => setPain(e.target.value)} /></label>
      <label>Domain<select value={domain} onChange={(e) => setDomain(e.target.value)}>
        <option value="software">Software</option><option value="hardware">Hardware</option><option value="both">Both</option>
      </select></label>
      <label>Source link (optional)<input type="url" value={source} onChange={(e) => setSource(e.target.value)} /></label>
      <label><input type="checkbox" checked={anonymous} onChange={(e) => setAnonymous(e.target.checked)} /> Anonymous to students</label>
      <button>Submit</button>
    </form>
    {status && <p role="status">{status}</p>}
  </details>;
}
