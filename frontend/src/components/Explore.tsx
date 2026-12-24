import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { IssueCard, type IssueItem } from "./IssueCard";
import { PaperCard, type PaperItem } from "./PaperCard";
import { ReleaseCard, type ReleaseItem } from "./ReleaseCard";
import { Matches } from "./Matches";

export type Feed = "issues" | "releases" | "papers";

export function Explore({ feed, onPropose }: {
  feed: Feed;
  onPropose: (title: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<(IssueItem | ReleaseItem | PaperItem)[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    if (search) params.set("q", search);
    apiRequest<(IssueItem | ReleaseItem | PaperItem)[]>(`/${feed}?${params}`)
      .then((data) => { if (active) setItems(data); })
      .catch(() => { if (active) setError("Could not load this feed. Check the API and try again."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [feed, search, revision]);

  async function meToo(id: number) {
    try {
      const updated = await apiRequest<IssueItem>(`/issues/${id}/me-too`, { method: "POST" });
      setItems((old) => old.map((item) => item.id === id ? updated : item));
      setError("");
    } catch {
      setError("Could not update this issue.");
    }
  }

  async function report(id: number) {
    const reason = window.prompt("Why are you reporting this issue?");
    if (!reason || reason.trim().length < 3) return;
    try {
      await apiRequest("/reports", { method: "POST", body: JSON.stringify({
        target_type: "issue", target_id: id, reason: reason.trim(),
      }) });
      setNotice("Report submitted.");
    } catch { setError("Could not submit report. Sign in and try again."); }
  }

  return (
    <section>
      <h2 style={{ color: "var(--cyan)", textTransform: "capitalize" }}>{feed}</h2>
      <form onSubmit={(e) => { e.preventDefault(); setSearch(query.trim()); }}
        style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem" }}>
        <input aria-label={`Search ${feed}`} placeholder={`$ search ${feed}_`}
          value={query} onChange={(e) => setQuery(e.target.value)} />
        <button type="submit">Search</button>
      </form>
      {loading && <p role="status">Loading…</p>}
      {error && <p role="alert">{error} <button onClick={() => setRevision((v) => v + 1)}>Retry</button></p>}
      {notice && <p role="status">{notice}</p>}
      {!loading && !error && items.length === 0 && <p>No results yet.</p>}
      <div style={{ display: "grid", gap: "0.75rem" }}>
        {!loading && items.map((item) => feed === "issues" ? (
          <div key={item.id}>
            <IssueCard issue={item as IssueItem} onMeToo={meToo} />
            <Matches issueId={item.id} />
            <button onClick={() => onPropose(item.title || "Issue")}>Generate proposal</button>
            <button onClick={() => void report(item.id)}>Report issue</button>
          </div>
        ) : feed === "releases" ? (
          <ReleaseCard key={item.id} release={item as ReleaseItem} />
        ) : <PaperCard key={item.id} paper={item as PaperItem} />)}
      </div>
    </section>
  );
}
