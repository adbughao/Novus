import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { IssueCard, type IssueItem } from "./IssueCard";
import { PaperCard, type PaperItem } from "./PaperCard";
import { ReleaseCard, type ReleaseItem } from "./ReleaseCard";
import { Matches, type AISettings } from "./Matches";
import { SubmitIssue } from "./SubmitIssue";
import { SaveButton } from "./Social";

export type Feed = "issues" | "releases" | "papers";

export function Explore({ feed, onPropose, ai, initialIssueId }: {
  feed: Feed;
  ai: AISettings;
  initialIssueId?: number;
  onPropose: (title: string, id: number) => void;
}) {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [items, setItems] = useState<(IssueItem | ReleaseItem | PaperItem)[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [revision, setRevision] = useState(0);
  const [page, setPage] = useState(0);
  const [source, setSource] = useState("");
  const [sort, setSort] = useState("relevant");
  const [tag, setTag] = useState("");
  const [year, setYear] = useState("");
  const [sources, setSources] = useState<{ id: number; name: string; kind: string }[]>([]);
  const [hasNext, setHasNext] = useState(false);
  const [pageCount, setPageCount] = useState(1);
  const [linkedIssue, setLinkedIssue] = useState<IssueItem | null>(null);
  const [domain, setDomain] = useState("");
  const [origin, setOrigin] = useState("outside");
  const [filters, setFilters] = useState({ field: "", course: "", sdg: "", difficulty: "", max_weeks: "", max_budget: "" });
  const [applied, setApplied] = useState(filters);

  useEffect(() => {
    if (initialIssueId) {
      apiRequest<IssueItem>(`/issues/${initialIssueId}`).then(setLinkedIssue)
        .catch(() => setError("This issue is unavailable."));
    }
  }, [initialIssueId]);

  useEffect(() => {
    apiRequest<typeof sources>("/discovery/sources").then(setSources).catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    const params = new URLSearchParams();
    params.set("limit", "76");
    params.set("offset", String(page * 15));
    params.set("sort", sort);
    if (tag) params.set("tag", tag);
    if (/^(19|20|21)\d{2}$/.test(year) && feed !== "issues") params.set("year", year);
    if (source) params.set("source", source);
    if (search) params.set("q", search);
    if (domain && (feed === "issues" || feed === "releases")) params.set("domain", domain);
    if (feed === "issues") Object.entries(applied).forEach(([key, value]) => { if (value) params.set(key, value); });
    if (feed === "papers") params.set("origin", origin);
    apiRequest<(IssueItem | ReleaseItem | PaperItem)[]>(`/${feed}?${params}`)
      .then((data) => {
        if (active) {
          setItems(data.slice(0, 15));
          setHasNext(data.length > 15);
          setPageCount(Math.max(1, page + Math.ceil(data.length / 15)));
        }
      })
      .catch(() => { if (active) setError("Could not load this feed. Check the API and try again."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [feed, search, revision, domain, origin, applied, page, source, sort, tag, year]);

  async function meToo(id: number) {
    try {
      const updated = await apiRequest<IssueItem>(`/issues/${id}/me-too`, { method: "POST" });
      setItems((old) => old.map((item) => item.id === id ? updated : item));
      setError("");
    } catch {
      setError("Sign in to react to this issue.");
    }
  }

  async function toggleBuilding(id: number) {
    try {
      const updated = await apiRequest<IssueItem>(`/issues/${id}/building`, { method: "POST" });
      setItems((old) => old.map((item) => item.id === id ? updated : item));
      setNotice(updated.building_by_me ? "Added to your active builds." : "Removed from active builds.");
      setError("");
    } catch {
      setError("Sign in to mark that you are building this.");
    }
  }

  async function report(id: number) {
    const reason = window.prompt("Why are you reporting this issue?");
    if (!reason || reason.trim().length < 3) return;
    try {
      await apiRequest("/reports", {
        method: "POST",
        body: JSON.stringify({ target_type: "issue", target_id: id, reason: reason.trim() }),
      });
      setNotice("Report submitted.");
    } catch {
      setError("Could not submit report. Sign in and try again.");
    }
  }

  return (
    <section className="stack">
      <div className="section-heading">
        <h2 style={{ color: "var(--cyan)", textTransform: "capitalize" }}>{feed}</h2>
        <button className="pill-btn" type="button" onClick={() => { setPage(0); setRevision((v) => v + 1); }}>
          Refresh feed
        </button>
      </div>

      {feed === "issues" && <SubmitIssue onCreated={(issue) => setItems((old) => [issue, ...old])} />}

      <div className="filter-panel">
        <form
          className="search-row"
          onSubmit={(e) => { e.preventDefault(); setSearch(query.trim()); setPage(0); }}
        >
          <input
            aria-label={`Search ${feed}`}
            placeholder={`Search ${feed} by keyword…`}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="submit" className="primary">Search</button>
        </form>

        <div className="filter-grid">
          {(feed === "issues" || feed === "releases") && (
            <label>Domain
              <select value={domain} onChange={(e) => { setDomain(e.target.value); setPage(0); }}>
                <option value="">All</option>
                <option value="software">Software</option>
                <option value="hardware">Hardware</option>
                <option value="both">Both</option>
              </select>
            </label>
          )}
          {feed === "papers" && (
            <label>Origin
              <select value={origin} onChange={(e) => { setOrigin(e.target.value); setPage(0); }}>
                <option value="outside">Outside university</option>
                <option value="campus">Campus</option>
              </select>
            </label>
          )}
          <label>Source
            <select value={source} onChange={(e) => { setSource(e.target.value); setPage(0); }}>
              <option value="">All sources</option>
              <option value="0">Student submissions</option>
              {sources.filter((s) => s.kind === feed.slice(0, -1)).map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
          </label>
          <label>Sort
            <select value={sort} onChange={(e) => { setSort(e.target.value); setPage(0); }}>
              <option value="relevant">Audience &amp; relevance</option>
              <option value="recent">Most recent</option>
            </select>
          </label>
          <label>Tag
            <input placeholder="e.g. ask-hn, esp32" value={tag} onChange={(e) => { setTag(e.target.value); setPage(0); }} />
          </label>
          {feed !== "issues" && (
            <label>Year
              <input type="number" min="1900" max="2100" value={year} onChange={(e) => { setYear(e.target.value); setPage(0); }} />
            </label>
          )}
        </div>

        {feed === "issues" && (
          <details>
            <summary>Project filters (field, course, SDG, budget, time)</summary>
            <form
              className="filter-grid"
              style={{ marginTop: "0.6rem" }}
              onSubmit={(e) => { e.preventDefault(); setApplied({ ...filters }); setPage(0); }}
            >
              {([
                ["field", "Field", undefined, undefined],
                ["course", "Course", undefined, undefined],
                ["sdg", "SDG number", 1, 17],
                ["difficulty", "Max difficulty", 1, 5],
                ["max_weeks", "Max weeks", 1, 104],
                ["max_budget", "Max budget (PHP)", 0, undefined],
              ] as const).map(([key, label, min, max]) => (
                <label key={key}>
                  {label}
                  <input
                    type={min === undefined ? "text" : "number"}
                    min={min}
                    max={max}
                    value={filters[key]}
                    onChange={(e) => setFilters({ ...filters, [key]: e.target.value })}
                  />
                </label>
              ))}
              <div className="actions" style={{ alignItems: "end" }}>
                <button className="primary">Apply filters</button>
                <button type="button" onClick={() => {
                  const empty = { field: "", course: "", sdg: "", difficulty: "", max_weeks: "", max_budget: "" };
                  setFilters(empty); setApplied(empty); setPage(0);
                }}>Clear</button>
              </div>
            </form>
          </details>
        )}
      </div>

      {loading && <p role="status">Loading…</p>}
      {error && <p role="alert">{error} <button onClick={() => setRevision((v) => v + 1)}>Retry</button></p>}
      {notice && <p role="status">{notice}</p>}

      {linkedIssue && (
        <div className="stack">
          <IssueCard issue={linkedIssue} onMeToo={meToo} onBuilding={toggleBuilding} />
          <div className="actions">
            <button className="primary" onClick={() => onPropose(linkedIssue.title, linkedIssue.id)}>
              Generate proposal
            </button>
          </div>
        </div>
      )}

      {!loading && !error && items.length === 0 && (
        <article className="social-card"><p>No results matched your filters yet.</p></article>
      )}

      <div className="stack">
        {!loading && items.map((item) => feed === "issues" ? (
          <div key={item.id} className="stack" style={{ gap: "0.4rem" }}>
            <IssueCard issue={item as IssueItem} onMeToo={meToo} onBuilding={toggleBuilding} />
            <div className="actions" style={{ paddingLeft: "0.25rem" }}>
              <SaveButton kind={feed} id={item.id} />
              <button className="pill-btn" onClick={() => onPropose(item.title || "Issue", item.id)}>
                Generate proposal
              </button>
              <button className="pill-btn" onClick={() => void report(item.id)}>Report issue</button>
            </div>
            <Matches issueId={item.id} ai={ai} />
          </div>
        ) : feed === "releases" ? (
          <div key={item.id} className="stack" style={{ gap: "0.35rem" }}>
            <ReleaseCard release={item as ReleaseItem} />
            <div className="actions" style={{ paddingLeft: "0.25rem" }}>
              <SaveButton kind={feed} id={item.id} />
            </div>
          </div>
        ) : (
          <div key={item.id} className="stack" style={{ gap: "0.35rem" }}>
            <PaperCard paper={item as PaperItem} />
            <div className="actions" style={{ paddingLeft: "0.25rem" }}>
              <SaveButton kind={feed} id={item.id} />
            </div>
          </div>
        ))}
      </div>

      <nav className="pagination" aria-label="Feed pages">
        {page > 0 && <button onClick={() => setPage(page - 1)}>Previous</button>}
        {Array.from({ length: Math.min(5, pageCount) }, (_, i) => Math.max(0, Math.min(page - 2, pageCount - 5)) + i)
          .map((n) => (
            <button
              key={n}
              aria-label={`Page ${n + 1}`}
              aria-current={n === page ? "page" : undefined}
              onClick={() => setPage(n)}
            >
              {n + 1}
            </button>
          ))}
        <button disabled={!hasNext} onClick={() => setPage(page + 1)}>Next page</button>
      </nav>
    </section>
  );
}
