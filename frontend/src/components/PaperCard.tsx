import type { ReactNode } from "react";

export interface PaperItem {
  id: number;
  origin: string;
  title: string;
  authors: string[];
  institution_name?: string | null;
  year?: number | null;
  abstract?: string | null;
  url: string;
  open_access?: boolean | null;
}

export function PaperCard({
  paper,
  actions,
}: {
  paper: PaperItem;
  actions?: ReactNode;
}) {
  return (
    <article className="feed-card card-split">
      <div className="card-main">
        <div className="card-meta-row">
          <div className="actions">
            <span className="tag-chip accent">{paper.origin === "campus" ? "Campus" : "Research"}</span>
            {paper.open_access && <span className="status-chip">Open access</span>}
          </div>
          {paper.year && <small>{paper.year}</small>}
        </div>
        <h3 className="card-title">{paper.title}</h3>
        {(paper.institution_name || paper.authors.length > 0) && (
          <small style={{ display: "block", marginBottom: "0.45rem" }}>
            {paper.institution_name ? `${paper.institution_name} · ` : ""}
            {paper.authors.slice(0, 5).join(", ")}
            {paper.authors.length > 5 ? " et al." : ""}
          </small>
        )}
        {paper.abstract && <p className="card-desc">{paper.abstract}</p>}
        <div className="card-links">
          <a href={paper.url} target="_blank" rel="noreferrer">Open link ↗</a>
        </div>
      </div>
      {actions && <div className="card-side-actions">{actions}</div>}
    </article>
  );
}
