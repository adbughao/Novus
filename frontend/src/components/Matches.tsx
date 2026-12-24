import { useState } from "react";
import { apiRequest } from "../api/client";

interface Match { id: number; title: string; url: string; score: number; kind: string; target_type: string }

export function Matches({ issueId }: { issueId: number }) {
  const [matches, setMatches] = useState<Match[] | null>(null);
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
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
        <strong>{m.kind}</strong> · {Math.round(m.score * 100)}% keyword similarity ·{" "}
        <a href={/^https?:\/\//i.test(m.url) ? m.url : undefined} target="_blank" rel="noreferrer">{m.title}</a>
      </p>)}
    </>}
  </section>;
}
