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
    <article
      style={{
        background: "var(--panel)",
        border: "1px solid var(--border)",
        borderRadius: "6px",
        padding: "1rem",
      }}
    >
      <h3 style={{ margin: "0 0 0.35rem", fontSize: "0.95rem", color: "var(--text)" }}>
        {release.title || "Untitled release"}
      </h3>
      {release.changelog_summary && (
        <p style={{ margin: "0 0 0.6rem", color: "var(--muted)", fontSize: "0.85rem" }}>
          {release.changelog_summary}
        </p>
      )}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "0.75rem" }}>
        <span style={{ color: "var(--muted)" }}>
          {release.tags.map((tag) => `[${tag}] `).join("")}
          {release.domain ? `[${release.domain}] ` : ""}
          {release.published_at ? release.published_at.slice(0, 10) : ""}
        </span>
        <a href={release.url} target="_blank" rel="noreferrer" style={{ color: "var(--cyan)" }}>
          Open original
        </a>
      </div>
    </article>
  );
}
