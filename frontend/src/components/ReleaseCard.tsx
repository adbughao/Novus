export interface ReleaseItem {
  id: number;
  title?: string | null;
  changelog_summary?: string | null;
  url: string;
  published_at?: string | null;
  tags: string[];
  domain?: string | null;
}

export function ReleaseCard({ release }: { release: ReleaseItem }) {
  return (
    <article className="feed-card">
      <div className="card-meta-row">
        <div className="actions">
          {release.domain && <span className="tag-chip accent">#{release.domain}</span>}
          {release.tags.slice(0, 5).map((tag) => (
            <span key={tag} className="tag-chip">{tag}</span>
          ))}
        </div>
        {release.published_at && <small>{release.published_at.slice(0, 10)}</small>}
      </div>
      <h3 className="card-title">{release.title || "Untitled release"}</h3>
      {release.changelog_summary && <p className="card-desc">{release.changelog_summary}</p>}
      <div className="card-actions">
        <a href={release.url} target="_blank" rel="noreferrer">Open original ↗</a>
      </div>
    </article>
  );
}
