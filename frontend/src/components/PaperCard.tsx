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

export function PaperCard({ paper }: { paper: PaperItem }) {
  return (
    <article
      style={{
        background: "var(--panel)",
        border: "1px solid var(--border)",
        borderRadius: "6px",
        padding: "1rem",
      }}
    >
      <h3 style={{ margin: "0 0 0.3rem", fontSize: "0.95rem", color: "var(--text)" }}>
        {paper.title}
      </h3>
      <p style={{ margin: "0 0 0.5rem", color: "var(--muted)", fontSize: "0.75rem" }}>
        {paper.institution_name ? `${paper.institution_name} · ` : ""}
        {paper.authors.join(", ")}
        {paper.year ? ` · ${paper.year}` : ""}
        {paper.open_access ? " · [OPEN ACCESS]" : ""}
      </p>
      {paper.abstract && (
        <p style={{ margin: "0 0 0.6rem", color: "var(--text)", fontSize: "0.85rem" }}>
          {paper.abstract}
        </p>
      )}
      <a href={paper.url} target="_blank" rel="noreferrer" style={{ color: "var(--cyan)", fontSize: "0.75rem" }}>
        Open link
      </a>
    </article>
  );
}
