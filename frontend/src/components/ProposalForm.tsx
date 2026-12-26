import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { SaveButton } from "./Social";

interface Proposal {
  related_sources?: { title: string; url: string; kind: string }[];
  title: string;
  summary: string;
  why_original: string;
  mvp_scope: string;
  stretch: string;
  weekly_plan: string[];
  risks: string[];
  parts_or_tools: string[];
  feasibility_score: number;
  generated_by: string;
  ai_note?: string | null;
}

interface SavedProposal { id: number; title: string; summary: string | null; visibility: string }

interface OriginalityResult {
  projects: { name: string; url: string | null; source: string; similarity: number }[];
  github_available: boolean;
}

export function ProposalForm({ initialTitle, issueId, aiProvider, aiModel, aiKey }: {
  initialTitle: string; issueId?: number; aiProvider: string; aiModel?: string; aiKey?: string;
}) {
  const [title, setTitle] = useState(initialTitle);
  const [description, setDescription] = useState("");
  useEffect(() => {
    if (issueId) apiRequest<{ pain_point?: string; body?: string }>(`/issues/${issueId}`)
      .then((i) => setDescription(i.pain_point || i.body || "")).catch(() => {});
  }, [issueId]);
  const [skills, setSkills] = useState("");
  const [weeks, setWeeks] = useState(8);
  const [team, setTeam] = useState(2);
  const [budget, setBudget] = useState(2000);
  const [domain, setDomain] = useState("software");
  const [goal, setGoal] = useState("portfolio");
  const [useAi, setUseAi] = useState(false);
  const [result, setResult] = useState<Proposal | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [generatedInput, setGeneratedInput] = useState<string | null>(null);
  const [saveStatus, setSaveStatus] = useState("");
  const [saved, setSaved] = useState<SavedProposal[] | null>(null);
  const [listError, setListError] = useState("");
  const [originality, setOriginality] = useState<OriginalityResult | null>(null);
  const [originalityStatus, setOriginalityStatus] = useState("");

  async function checkOriginality() {
    setOriginalityStatus("Checking…");
    setOriginality(null);
    try {
      setOriginality(await apiRequest<OriginalityResult>("/proposals/originality", {
        method: "POST", body: JSON.stringify({ title, issue_id: title === initialTitle ? issueId : undefined }),
      }));
      setOriginalityStatus("");
    } catch { setOriginalityStatus("Could not check originality. Sign in and try again."); }
  }

  async function loadSaved() {
    setListError("");
    try {
      setSaved(await apiRequest<SavedProposal[]>("/proposals"));
    } catch {
      setListError("Could not load saved proposals. Sign in and try again.");
    }
  }

  async function generate() {
    setBusy(true);
    setError("");
    setResult(null);
    setGeneratedInput(null);
    setSaveStatus("");
    const input = JSON.stringify({
      issue_title: title,
      problem_description: description,
      issue_id: title === initialTitle ? issueId : undefined,
      constraints: { skills: skills.split(",").map((s) => s.trim()).filter(Boolean),
        weeks, team_size: team, budget_php: budget, domain, goal },
    });
    try {
      const useProvider = useAi && aiProvider !== "none" && !!aiModel && (aiProvider === "ollama" || !!aiKey);
      const generated = await apiRequest<Proposal>("/proposals/generate", {
        method: "POST",
        body: useProvider ? JSON.stringify({ ...JSON.parse(input), ai_model: aiModel, ai_provider: aiProvider }) : input,
      }, useProvider && aiProvider !== "ollama" ? aiKey : undefined);
      setResult(generated);
      setGeneratedInput(JSON.stringify({ ...JSON.parse(input), result: generated }));
    } catch {
      setError("Could not generate a proposal. Check the API and try again.");
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    if (!generatedInput) return;
    try {
      await apiRequest("/proposals", { method: "POST", body: generatedInput });
      setSaveStatus("Saved to your account.");
    } catch {
      setSaveStatus("Could not save. Sign in and try again.");
    }
  }

  return (
    <section>
      <h2 style={{ color: "var(--cyan)" }}>Proposal generator</h2>
      <p>Novus finds related indexed sources and builds a constrained template for free.
        Optional AI uses your selected provider and may incur charges. Search similar projects to check existing work.</p>
      <form onSubmit={(e) => { e.preventDefault(); void generate(); }}
        style={{ display: "grid", gap: "0.75rem", maxWidth: "560px" }}>
        <label>Issue title<input required maxLength={200} value={title} onChange={(e) => {
          setTitle(e.target.value); setOriginality(null); setOriginalityStatus("");
        }} /></label>
        <label>Problem details<textarea value={description} maxLength={4000}
          placeholder="Who experiences the problem? What happens today?" onChange={(e) => setDescription(e.target.value)} /></label>
        <label>Skills (comma separated)<input value={skills} onChange={(e) => setSkills(e.target.value)} /></label>
        <label>Domain<select value={domain} onChange={(e) => setDomain(e.target.value)}>
          <option value="software">Software</option><option value="hardware">Hardware</option><option value="both">Both</option>
        </select></label>
        <label>Goal<select value={goal} onChange={(e) => setGoal(e.target.value)}>
          <option value="portfolio">Portfolio</option><option value="research">Research</option><option value="capstone">Capstone</option>
        </select></label>
        <label>Weeks<input type="number" min={1} value={weeks} onChange={(e) => setWeeks(Number(e.target.value))} required /></label>
        <label>Team size<input type="number" min={1} value={team} onChange={(e) => setTeam(Number(e.target.value))} required /></label>
        <label>Budget (PHP)<input type="number" min={0} value={budget} onChange={(e) => setBudget(Number(e.target.value))} required /></label>
        {aiProvider !== "none" && aiModel && (aiProvider === "ollama" || aiKey) && <label><input type="checkbox" checked={useAi}
          onChange={(e) => setUseAi(e.target.checked)} /> Generate with selected AI provider (cloud usage may incur charges)</label>}
        {useAi && <p>Estimated request size: about {Math.ceil((title.length + skills.length + 1200) / 4)} input tokens.
          Your issue and constraints are sent to your selected provider.</p>}
        <button disabled={busy}>{busy ? "Generating…" : "Generate proposal"}</button>
      </form>
      {error && <p role="alert">{error}</p>}
      <section>
        <button type="button" disabled={title.trim().length < 3} onClick={() => void checkOriginality()}>
          Check similar projects
        </button>
        <p>This sends the title to GitHub search and checks your own and public Novus proposals.</p>
        {originalityStatus && <p role="status">{originalityStatus}</p>}
        {originality && <>
          {!originality.github_available && <p>GitHub search unavailable.</p>}
          {originality.projects.length === 0 && <p>No matching titles found. This does not establish originality.</p>}
          <ul>{originality.projects.map((p) => <li key={p.source + p.name}>
            {p.url ? <a href={p.url} target="_blank" rel="noreferrer">{p.name}</a> : p.name}
            {" · "}{p.source} · {Math.round(p.similarity * 100)}% title similarity
          </li>)}</ul>
        </>}
      </section>
      {result && <article style={{ marginTop: "1rem", background: "var(--panel)", padding: "1rem" }}>
        <h3>{result.title}</h3><p>{result.summary}</p>
        <p>Generated by {result.generated_by === "user_ai" ? "your AI provider" : "template"}</p>
        {result.ai_note && <p role="status" className="notice-banner">{result.ai_note}</p>}
        <p>Feasibility score {Math.round(result.feasibility_score * 100)}%</p>
        <h4>Originality</h4><p>{result.why_original}</p>
        <h4>Related sources</h4>
        {result.related_sources?.length ? <ul>{result.related_sources.map((s) => <li key={s.url}>
          {/^https?:\/\//i.test(s.url) ? <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a> : s.title} · {s.kind}
        </li>)}</ul> : <p>No linked solutions yet. Start from an Issue to include matching sources.</p>}
        <h4>MVP scope</h4><p>{result.mvp_scope}</p>
        <h4>Stretch</h4><p>{result.stretch}</p>
        <h4>Tools</h4><p>{result.parts_or_tools.join(", ")}</p>
        <h4>Plan</h4><ul>{result.weekly_plan.map((s) => <li key={s}>{s}</li>)}</ul>
        <h4>Risks</h4><ul>{result.risks.map((s) => <li key={s}>{s}</li>)}</ul>
        <button onClick={() => void save()} disabled={saveStatus === "Saved to your account."}>Save proposal</button>
        {saveStatus && <p role="status">{saveStatus}</p>}
      </article>}
      <section style={{ marginTop: "1.5rem" }}>
        <button onClick={() => void loadSaved()}>View my saved proposals</button>
        {listError && <p role="alert">{listError}</p>}
        {saved && (saved.length ? saved.map((p) => <article key={p.id}>
          <h3>{p.title}</h3><p>{p.summary}</p>
          <SaveButton kind="proposals" id={p.id} />
          <button onClick={() => { apiRequest(`/proposals/${p.id}/visibility`, {
            method: "PATCH", body: JSON.stringify({ public: p.visibility !== "public" }),
          }).then(() => void loadSaved()).catch(() => setListError("Could not change visibility.")); }}>
            {p.visibility === "public" ? "Make private" : "Share publicly"}</button>
        </article>) : <p>No saved proposals yet.</p>)}
      </section>
    </section>
  );
}
