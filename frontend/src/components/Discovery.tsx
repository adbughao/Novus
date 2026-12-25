import { useEffect, useRef, useState } from "react";
import { apiRequest } from "../api/client";

interface Solution { kind: string; id: number; title: string; url: string | null; score: number; method?: string; summary?: string }
interface Result { issue: { id: number; title: string; pain_point?: string } | null; solutions: Solution[]; method?: string }

export function Discovery({ onPropose }: { onPropose: (title: string, id: number) => void }) {
  const [result, setResult] = useState<Result | null>(null);
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7));
  const [archive, setArchive] = useState<{ id: number; title: string; report_count: number }[] | null>(null);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const started = useRef(false);
  async function random() {
    setBusy(true); setStatus("");
    try { setResult(await apiRequest<Result>("/discovery/random")); }
    catch { setStatus("Discovery is unavailable. Try again."); }
    finally { setBusy(false); }
  }
  async function loadArchive() {
    try { setArchive(await apiRequest(`/discovery/archive?month=${month}`)); setStatus(""); }
    catch { setStatus("Could not load archive."); }
  }
  useEffect(() => {
    if (!started.current) { started.current = true; void random(); }
  }, []);
  return <section className="stack">
    <article className="social-card hero-card"><span className="eyebrow">PROJECT DISCOVERY</span>
      <h2>Find your next project</h2>
      <p>Explore a real problem alongside related releases, papers and public student posts. No AI key is needed.</p>
      <button className="primary" disabled={busy} onClick={() => void random()}>{busy ? "Searching…" : "Random problem & solutions"}</button>
    </article>
    {status && <p role="status">{status}</p>}
    {result && (result.issue ? <article className="social-card stack">
      <span className="eyebrow">MATCHED ISSUE</span><h2>{result.issue.title}</h2><p>{result.issue.pain_point}</p>
      <h3>Related material</h3>
      {result.solutions.length ? result.solutions.map((s) => <div key={s.kind + s.id} className="related-row">
        <small>{s.kind} · {Math.round(s.score * 100)}% {s.method || "keyword"} similarity</small>
        {s.url && /^(https?:\/\/|\/\?)/i.test(s.url) ? <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a> : <span>{s.title}</span>}
        {s.summary && <p>{s.summary}</p>}
      </div>) : <p>No sufficiently close material found. Try another problem.</p>}
      <button onClick={() => onPropose(result.issue!.title, result.issue!.id)}>Generate proposal</button>
    </article> : <p>No public issues available yet.</p>)}
    <article className="social-card stack"><h2>Monthly archive</h2><p>Top 50 issues first seen in the selected month, ranked by report count.</p>
      <label>Month <input type="month" value={month} onChange={(e) => setMonth(e.target.value)} /></label>
      <button onClick={() => void loadArchive()}>View archive</button>
      {archive?.map((a, i) => <div className="related-row" key={a.id}>
        <span>{i + 1}. {a.title} · {a.report_count} reports</span>
        <button onClick={() => onPropose(a.title, a.id)}>Generate proposal</button></div>)}
      {archive?.length === 0 && <p>No issues for this month.</p>}
    </article>
  </section>;
}
