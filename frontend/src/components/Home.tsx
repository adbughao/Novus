import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import type { Feed } from "./Explore";

interface Entry { id: number; title: string | null }
const feeds: Feed[] = ["issues", "releases", "papers"];

export function Home({ onOpen }: { onOpen: (feed: Feed) => void }) {
  const [entries, setEntries] = useState<Partial<Record<Feed, Entry[]>>>({});
  const [error, setError] = useState(false);
  useEffect(() => {
    let active = true;
    Promise.allSettled(feeds.map((feed) => apiRequest<Entry[]>(`/${feed}?limit=5`))).then((results) => {
      if (!active) return;
      const next: Partial<Record<Feed, Entry[]>> = {};
      results.forEach((result, i) => {
        if (result.status === "fulfilled") next[feeds[i]] = result.value;
        else setError(true);
      });
      setEntries(next);
    });
    return () => { active = false; };
  }, []);
  return <section>
    <h2 style={{ color: "var(--cyan)" }}>Welcome to Novus</h2>
    <p>Discover problems, technology and research for your next student project.</p>
    {error && <p role="alert">Some feeds could not be loaded.</p>}
    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "1rem" }}>
      {feeds.map((feed) => <article key={feed} style={{ background: "var(--panel)", padding: "1rem", border: "1px solid var(--border)" }}>
        <h3 style={{ textTransform: "capitalize" }}>{feed}</h3>
        <ul>{entries[feed]?.map((entry) => <li key={entry.id}>{entry.title || "Untitled"}</li>)}</ul>
        <button onClick={() => onOpen(feed)}>Browse {feed}</button>
      </article>)}
    </div>
  </section>;
}
