export interface IssueItem {
  id: number;
  title: string;
  pain_point?: string | null;
  status: string;
  domain?: string | null;
  tags: string[];
  report_count: number;
  source_urls?: string[];
  origin?: string;
  first_seen?: string | null;
  last_seen?: string | null;
  difficulty?: number | null;
  est_weeks?: number | null;
  est_budget_php?: number | null;
}

export function IssueCard({
  issue,
  onMeToo,
}: {
  issue: IssueItem;
  onMeToo?: (id: number) => void;
}) {
  return (
    <article
      style={{
        background: "var(--panel)",
        border: "1px solid var(--border)",
        borderRadius: "6px",
        padding: "1rem",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem" }}>
        <span style={{ color: "var(--green)", fontSize: "0.75rem" }}>
          [ {issue.status.toUpperCase()} ]
        </span>
        <span style={{ color: "var(--muted)", fontSize: "0.75rem" }}>
          {issue.report_count} report{issue.report_count === 1 ? "" : "s"}
        </span>
      </div>
      <h3 style={{ margin: "0.4rem 0", fontSize: "0.95rem", color: "var(--text)" }}>
        {issue.title}
      </h3>
      {issue.origin === "app_review" && <p>From app reviews</p>}
      {issue.first_seen && <small>First seen {new Date(issue.first_seen).toLocaleDateString()}
        {issue.last_seen && ` · Last seen ${new Date(issue.last_seen).toLocaleDateString()}`}</small>}
      {(issue.difficulty != null || issue.est_weeks != null || issue.est_budget_php != null) && <p>
        {issue.difficulty != null && `Difficulty ${issue.difficulty}/5 · `}
        {issue.est_weeks != null && `${issue.est_weeks} weeks · `}
        {issue.est_budget_php != null && `PHP ${issue.est_budget_php}`}
      </p>}
      {issue.pain_point && (
        <p style={{ margin: "0.25rem 0 0.75rem", color: "var(--muted)", fontSize: "0.85rem" }}>
          {issue.pain_point}
        </p>
      )}
      {issue.source_urls?.filter((url) => /^https?:\/\//i.test(url)).map((url, index) => (
        <a key={url} href={url} target="_blank" rel="noreferrer"
          style={{ color: "var(--cyan)", fontSize: "0.8rem", marginRight: "0.6rem" }}>
          Source {index + 1}
        </a>
      ))}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
        <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
          {issue.domain && (
            <span style={{ color: "var(--cyan)", fontSize: "0.75rem" }}>#{issue.domain}</span>
          )}
          {issue.tags.map((tag) => (
            <span key={tag} style={{ color: "var(--muted)", fontSize: "0.75rem" }}>
              #{tag}
            </span>
          ))}
        </div>
        {onMeToo && (
          <button
            onClick={() => onMeToo(issue.id)}
            style={{
              background: "transparent",
              color: "var(--cyan)",
              border: "1px solid var(--cyan)",
              borderRadius: "4px",
              padding: "0.25rem 0.6rem",
              fontSize: "0.75rem",
              cursor: "pointer",
              fontFamily: "inherit",
            }}
          >
            I have this too
          </button>
        )}
      </div>
    </article>
  );
}
