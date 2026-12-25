import { useState } from "react";
import { apiRequest } from "../api/client";
import type { IssueItem } from "./IssueCard";

export function SubmitIssue({ onCreated }: { onCreated: (issue: IssueItem) => void }) {
  const [title, setTitle] = useState("");
  const [pain, setPain] = useState("");
  const [domain, setDomain] = useState("software");
  const [source, setSource] = useState("");
  const [anonymous, setAnonymous] = useState(false);
  const [visibility, setVisibility] = useState("public");
  const [field, setField] = useState("");
  const [course, setCourse] = useState("");
  const [sdg, setSdg] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [weeks, setWeeks] = useState("");
  const [budget, setBudget] = useState("");
  const [status, setStatus] = useState("");
  async function submit() {
    try {
      const issue = await apiRequest<IssueItem>("/issues", { method: "POST", body: JSON.stringify({
        title, pain_point: pain, domain, is_anonymous: anonymous, visibility, ...(source ? { source_url: source } : {}),
        field: field.split(",").map((v) => v.trim()).filter(Boolean), course: course || null,
        sdg: sdg ? [Number(sdg)] : [], difficulty: difficulty ? Number(difficulty) : null,
        est_weeks: weeks ? Number(weeks) : null, est_budget_php: budget ? Number(budget) : null,
      }) });
      onCreated(issue); setTitle(""); setPain(""); setSource(""); setStatus("Issue submitted.");
    } catch { setStatus("Could not submit. Sign in and check for an existing issue with this title."); }
  }
  return <details><summary>Submit an issue</summary>
    <form onSubmit={(e) => { e.preventDefault(); void submit(); }} style={{ display: "grid", gap: "0.5rem", maxWidth: 500 }}>
      <label>Title<input required minLength={4} maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} /></label>
      <label>Audience<select value={visibility} onChange={(e) => setVisibility(e.target.value)}>
        <option value="public">Public</option><option value="unlisted">Unlisted</option><option value="private">Only me</option>
      </select></label>
      <label>Problem<textarea maxLength={500} value={pain} onChange={(e) => setPain(e.target.value)} /></label>
      <label>Domain<select value={domain} onChange={(e) => setDomain(e.target.value)}>
        <option value="software">Software</option><option value="hardware">Hardware</option><option value="both">Both</option>
      </select></label>
      <label>Source link (optional)<input type="url" value={source} onChange={(e) => setSource(e.target.value)} /></label>
      <details><summary>Project details (optional)</summary>
        <label>Fields, comma separated<input value={field} onChange={(e) => setField(e.target.value)} /></label>
        <label>Course<input value={course} maxLength={100} onChange={(e) => setCourse(e.target.value)} /></label>
        <label>SDG number<input type="number" min={1} max={17} value={sdg} onChange={(e) => setSdg(e.target.value)} /></label>
        <label>Difficulty (1–5)<input type="number" min={1} max={5} value={difficulty} onChange={(e) => setDifficulty(e.target.value)} /></label>
        <label>Estimated weeks<input type="number" min={1} max={104} value={weeks} onChange={(e) => setWeeks(e.target.value)} /></label>
        <label>Estimated budget (PHP)<input type="number" min={0} value={budget} onChange={(e) => setBudget(e.target.value)} /></label>
      </details>
      <label><input type="checkbox" checked={anonymous} onChange={(e) => setAnonymous(e.target.checked)} /> Anonymous to students</label>
      <button>Submit</button>
    </form>
    {status && <p role="status">{status}</p>}
  </details>;
}
