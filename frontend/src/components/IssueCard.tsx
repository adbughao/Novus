import type { ReactNode } from "react";

export interface IssueItem {
  id: number;
  title: string;
  pain_point?: string | null;
  body?: string | null;
  status: string;
  domain?: string | null;
  tags: string[];
  report_count: number;
  builder_count?: number;
  building_by_me?: boolean;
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
  onBuilding,
  actions,
}: {
  issue: IssueItem;
  onMeToo?: (id: number) => void;
  onBuilding?: (id: number) => void;
  actions?: ReactNode;
}) {
  return (
    <article className="feed-card card-split">
      <div className="card-main">
        <div className="card-meta-row">
          <div className="actions">
            <span className="status-chip">{issue.status}</span>
            {issue.origin === "app_review" && <span className="tag-chip">App review</span>}
            {issue.domain && <span className="tag-chip accent">#{issue.domain}</span>}
          </div>
          <small>
            {issue.report_count} report{issue.report_count === 1 ? "" : "s"}
            {(issue.builder_count ?? 0) > 0 && ` · ${issue.builder_count} building`}
          </small>
        </div>

        <h3 className="card-title">{issue.title}</h3>

        {issue.first_seen && (
          <small>
            First seen {new Date(issue.first_seen).toLocaleDateString()}
            {issue.last_seen && ` · Last seen ${new Date(issue.last_seen).toLocaleDateString()}`}
          </small>
        )}

        {(issue.difficulty != null || issue.est_weeks != null || issue.est_budget_php != null) && (
          <p className="card-desc" style={{ marginTop: "0.3rem" }}>
            {issue.difficulty != null && `Difficulty ${issue.difficulty}/5 · `}
            {issue.est_weeks != null && `${issue.est_weeks} weeks · `}
            {issue.est_budget_php != null && `PHP ${issue.est_budget_php}`}
          </p>
        )}

        {(issue.pain_point || issue.body) && (
          <p className="card-desc" style={{ marginTop: "0.35rem" }}>
            {issue.pain_point || issue.body}
          </p>
        )}

        {!!issue.source_urls?.filter((url) => /^https?:\/\//i.test(url)).length && (
          <div className="card-links">
            {issue.source_urls
              .filter((url) => /^https?:\/\//i.test(url))
              .map((url, index) => (
                <a key={url} href={url} target="_blank" rel="noreferrer">
                  Source {index + 1} ↗
                </a>
              ))}
          </div>
        )}

        {!!issue.tags.length && (
          <div className="card-tags">
            {issue.tags.slice(0, 8).map((tag) => (
              <span key={tag} className="tag-chip">#{tag}</span>
            ))}
          </div>
        )}
      </div>

      {(onMeToo || onBuilding || actions) && (
        <div className="card-side-actions">
          {actions}
          {onMeToo && (
            <button className="pill-btn" onClick={() => onMeToo(issue.id)}>
              I have this too
            </button>
          )}
          {onBuilding && (
            <button
              className={issue.building_by_me ? "pill-btn build active" : "pill-btn build"}
              aria-pressed={!!issue.building_by_me}
              onClick={() => onBuilding(issue.id)}
            >
              {issue.building_by_me ? "Building this ✓" : "I am building this"}
            </button>
          )}
        </div>
      )}
    </article>
  );
}
