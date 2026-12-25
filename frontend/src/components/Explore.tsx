import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { IssueCard, type IssueItem } from "./IssueCard";
import { PaperCard, type PaperItem } from "./PaperCard";
import { ReleaseCard, type ReleaseItem } from "./ReleaseCard";
import { Matches, type AISettings } from "./Matches";
import { SubmitIssue } from "./SubmitIssue";

export type Feed = "issues" | "releases" | "papers";

export function Explore({ feed, onPropose, ai }: {
  feed: Feed;
  ai: AISettings;
  onPropose: (title: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<(IssueItem | ReleaseItem | PaperItem)[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  const [domain, setDomain] = useState("");
  const [origin, setOrigin] = useState("outside");
  const [filters, setFilters] = useState({ field: "", course: "", sdg: "", difficulty: "", max_weeks: "", max_budget: "" });
  const [applied, setApplied] = useState(filters);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    if (search) params.set("q", search);
    if (domain && feed === "issues") params.set("domain", domain);
    if (feed === "issues") Object.entries(applied).forEach(([key, value]) => { if (value) params.set(key, value); });
    if (feed === "papers") params.set("origin", origin);
    apiRequest<(IssueItem | ReleaseItem | PaperItem)[]>(`/${feed}?${params}`)
      .then((data) => { if (active) setItems(data); })
      .catch(() => { if (active) setError("Could not load this feed. Check the API and try again."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [feed, search, revision, domain, origin, applied]);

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
      {feed === "issues" && <SubmitIssue onCreated={(issue) => setItems((old) => [issue, ...old])} />}
      {feed === "issues" && <label>Domain <select value={domain} onChange={(e) => setDomain(e.target.value)}>
        <option value="">All</option><option value="software">Software</option>
        <option value="hardware">Hardware</option><option value="both">Both</option>
      </select></label>}
      {feed === "issues" && <details><summary>Project filters</summary>
        <form onSubmit={(e) => { e.preventDefault(); setApplied({ ...filters }); }}>
          {([
            ["field", "Field", undefined, undefined], ["course", "Course", undefined, undefined],
            ["sdg", "SDG number", 1, 17], ["difficulty", "Maximum difficulty", 1, 5],
            ["max_weeks", "Maximum weeks", 1, 104], ["max_budget", "Maximum budget (PHP)", 0, undefined],
          ] as const).map(([key, label, min, max]) => <label key={key}>{label}
            <input type={min === undefined ? "text" : "number"} min={min} max={max} value={filters[key]}
              onChange={(e) => setFilters({ ...filters, [key]: e.target.value })} />
          </label>)}
          <button>Apply filters</button>{" "}
          <button type="button" onClick={() => {
            const empty = { field: "", course: "", sdg: "", difficulty: "", max_weeks: "", max_budget: "" };
            setFilters(empty); setApplied(empty);
          }}>Clear</button>
        </form>
      </details>}
      {feed === "papers" && <label>Origin <select value={origin} onChange={(e) => setOrigin(e.target.value)}>
        <option value="outside">Outside university</option><option value="campus">Campus</option>
      </select></label>}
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
            <Matches issueId={item.id} ai={ai} />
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
