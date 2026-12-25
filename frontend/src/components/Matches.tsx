import { useState } from "react";
import { apiRequest } from "../api/client";
import { similarityPercent } from "../format";

interface Match { id: number; match_id?: number; title: string; url: string; score: number; kind: string; target_type: string; verified_by: string; advantages?: string | null; disadvantages?: string | null }
export interface AISettings { provider: string; model: string; key: string }

export function Matches({ issueId, ai }: { issueId: number; ai: AISettings }) {
  const [matches, setMatches] = useState<Match[] | null>(null);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
  async function verify(id: number) {
    setError("");
    try {
      const verdict = await apiRequest<{ advantages: string; disadvantages: string }>(`/matches/${id}/verify`, {
        method: "POST", body: JSON.stringify({ provider: ai.provider, model: ai.model }),
      }, ai.provider === "ollama" ? undefined : ai.key);
      setMatches((old) => old?.map((m) => m.match_id === id ? { ...m, ...verdict, verified_by: "user_ai" } : m) ?? null);
    } catch { setError("AI verification failed. Check your account and provider settings."); }
  }
  async function toggle() {
    setOpen(!open);
    if (open || matches) return;
    try { setMatches(await apiRequest<Match[]>(`/matches/issues/${issueId}`)); }
    catch { setError("Could not load matches."); }
  }
  return <section>
    <button onClick={() => void toggle()} aria-expanded={open}>Compare solutions</button>
    {open && <>
      {error && <p role="alert">{error}</p>}
      {!matches && !error && <p>Loading matches…</p>}
      {matches?.length === 0 && <p>No close keyword matches found.</p>}
      {matches?.map((m) => <p key={`${m.target_type}-${m.id}`}>
        <strong>{m.kind}</strong> · {similarityPercent(m.score)}% {m.verified_by === "keyword_score" ? "keyword" : "semantic"} similarity ·{" "}
        <a href={/^https?:\/\//i.test(m.url) ? m.url : undefined} target="_blank" rel="noreferrer">{m.title}</a>
        {m.advantages && <span> · Pros: {m.advantages}</span>}
        {m.disadvantages && <span> · Cons: {m.disadvantages}</span>}
        {m.match_id && ai.provider !== "none" && ai.model && (ai.provider === "ollama" || ai.key) &&
          <button onClick={() => void verify(m.match_id!)}>Verify with AI</button>}
      </p>)}
    </>}
  </section>;
}
