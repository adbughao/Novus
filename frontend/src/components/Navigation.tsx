import type { ReactNode } from "react";

const paths: Record<string, string> = {
  home: "M3 10l9-7 9 7v10H3z", issues: "M12 3l9 5v8l-9 5-9-5V8z",
  releases: "M4 7h16v13H4z M8 3h8v4", papers: "M6 3h9l4 4v14H6z M9 11h7 M9 15h7",
  proposal: "M4 20l4-1L20 7l-3-3L5 16z", channels: "M3 4h18v13H9l-6 4z",
  labs: "M9 3h6 M10 3v7L4 20h16l-6-10V3", squads: "M8 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M2 21v-3a6 6 0 0 1 12 0v3 M17 5a4 4 0 0 1 0 8 M17 15a5 5 0 0 1 5 5",
  leaderboard: "M3 20v-7h5v7 M9 20V5h5v15 M15 20V9h5v11",
  institutions: "M3 9l9-6 9 6 M5 10v9 M10 10v9 M15 10v9 M20 10v9 M2 21h20",
  moderation: "M12 3l8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6z",
  account: "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M4 21v-2a8 8 0 0 1 16 0v2",
  settings: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8 M12 2v3 M12 19v3 M2 12h3 M19 12h3 M5 5l2 2 M17 17l2 2 M5 19l2-2 M17 7l2-2",
  discover: "M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5z",
  profile: "M4 4h16v16H4z M9 9h6 M8 16h8",
};

export function Icon({ name }: { name: string }): ReactNode {
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name] || paths.profile} /></svg>;
}
