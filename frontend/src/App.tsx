import { useEffect, useState } from "react";
import { apiRequest } from "./api/client";
import { Moderation } from "./components/Moderation";
import { Leaderboard } from "./components/Leaderboard";
import { Institutions } from "./components/Institutions";
import { Squads } from "./components/Squads";
import { Channels } from "./components/Channels";
import { Labs } from "./components/Labs";
import { Account } from "./components/Account";
import { Home } from "./components/Home";
import { Explore } from "./components/Explore";
import { ProposalForm } from "./components/ProposalForm";
import { useReduceMotion } from "./hooks/useReduceMotion";
import { Icon } from "./components/Navigation";
import { Discovery } from "./components/Discovery";
import { Social } from "./components/Social";
import { Avatar, type AvatarConfig } from "./components/Avatar";

type Tab = "home" | "issues" | "releases" | "papers" | "proposal" | "moderation" | "squads" | "channels" | "labs" | "account" | "settings" | "leaderboard" | "institutions" | "discover" | "profile";

export function App() {
  const [verification, setVerification] = useState("");
  useEffect(() => {
    const params = new URLSearchParams(window.location.hash.slice(1));
    const token = params.get("verify");
    if (!token) return;
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    apiRequest("/auth/verify", { method: "POST", body: JSON.stringify({ token }) })
      .then(() => setVerification("Email verified. You can now sign in."))
      .catch(() => setVerification("Verification link is invalid or expired."));
  }, []);
  const [proposalTitle, setProposalTitle] = useState("");
  const [proposalIssueId, setProposalIssueId] = useState<number | undefined>();
  const [publicProposal, setPublicProposal] = useState<{ id: number; title: string; summary: string | null } | null>(null);
  useEffect(() => {
    const pid = Number(new URLSearchParams(window.location.search).get("publicProposal"));
    if (!pid) return;
    apiRequest<{ id: number; title: string; summary: string | null }>(`/proposals/public/${pid}`)
      .then(setPublicProposal).catch(() => {});
  }, []);
  const [profileName, setProfileName] = useState<string | undefined>(() => new URLSearchParams(window.location.search).get("profile") || undefined);
  const [role, setRole] = useState("");
  const [me, setMe] = useState<{ username: string; role: string; avatar?: Partial<AvatarConfig> | null } | null>(null);
  const [mobileMenu, setMobileMenu] = useState(false);
  useEffect(() => {
    const refresh = () => {
      apiRequest<{ username: string; role: string; avatar?: Partial<AvatarConfig> | null }>("/auth/me")
        .then((u) => { setRole(u.role); setMe(u); })
        .catch(() => { setRole(""); setMe(null); });
    };
    refresh(); window.addEventListener("novus-session", refresh);
    return () => window.removeEventListener("novus-session", refresh);
  }, []);
  const [tab, setTab] = useState<Tab>(() => {
    const params = new URLSearchParams(window.location.search);
    return params.has("issue") ? "issues" : params.has("profile") ? "profile" : params.has("publicProposal") ? "proposal" : params.get("tab") === "squads" ? "squads" : "home";
  });
  const [reduceMotion, setReduceMotion] = useReduceMotion();
  const [light, setLight] = useState(() => localStorage.getItem("novus_theme") === "light");
  useEffect(() => {
    document.documentElement.classList.toggle("light-theme", light);
    localStorage.setItem("novus_theme", light ? "light" : "dark");
  }, [light]);
  const [highContrast, setHighContrast] = useState(() => localStorage.getItem("novus_contrast") === "true");
  const [fontScale, setFontScale] = useState(() => localStorage.getItem("novus_font_scale") || "100");
  useEffect(() => {
    document.documentElement.classList.toggle("high-contrast", highContrast);
    document.documentElement.style.fontSize = `${fontScale}%`;
    localStorage.setItem("novus_contrast", String(highContrast));
    localStorage.setItem("novus_font_scale", fontScale);
  }, [highContrast, fontScale]);
  const [aiProvider, setAiProvider] = useState("none");
  const [aiModel, setAiModel] = useState("gpt-4o-mini");
  const [aiKey, setAiKey] = useState("");
  const [aiStatus, setAiStatus] = useState<string | null>(null);
  const [customProviders, setCustomProviders] = useState<string[]>([]);
  useEffect(() => {
    apiRequest<string[]>("/ai/providers").then(setCustomProviders).catch(() => {});
  }, []);

  async function handleTestAi() {
    setAiStatus("Testing...");
    try {
      const res = await apiRequest<{ ok: boolean }>("/ai/test", {
        method: "POST",
        body: JSON.stringify({ provider: aiProvider, model: aiModel }),
      }, aiProvider !== "none" && aiProvider !== "ollama" ? aiKey || undefined : undefined);
      setAiStatus(res.ok ? "Connected" : "Failed");
    } catch {
      setAiStatus("Failed (API offline)");
    }
  }

  return (
    <div className="app-shell">
      <aside className={mobileMenu ? "sidebar menu-open" : "sidebar"}>
        <button className="brand" onClick={() => setTab("home")}>
          <span className="brand-mark" aria-hidden="true">N</span><span>Novus<small>Student network</small></span>
        </button>
        <nav className="main-nav" aria-label="Main navigation">
          {(["home", "discover", "issues", "releases", "papers", "proposal", "channels", "labs", "squads", "leaderboard", "profile", "account", "settings",
            ...(role === "admin" || role === "institution_admin" ? ["institutions" as Tab] : []),
            ...(role === "admin" ? ["moderation" as Tab] : [])] as Tab[]).map((t) => (
            <button key={t} className={tab === t ? "nav-item active" : "nav-item"}
              data-primary={["home", "discover", "issues", "profile"].includes(t)}
              aria-current={tab === t ? "page" : undefined} onClick={() => {
                if (t === "profile") setProfileName(undefined);
                setTab(t); setMobileMenu(false);
              }}>
              <Icon name={t} /><span>{t === "moderation" ? "Admin dashboard" : t}</span>
            </button>
          ))}
          <button className="mobile-more" aria-expanded={mobileMenu} onClick={() => setMobileMenu(!mobileMenu)}>
            <Icon name="profile" /><span>{mobileMenu ? "Close" : "More"}</span>
          </button>
        </nav>
        {me && (
          <button className="sidebar-user" onClick={() => { setProfileName(undefined); setTab("profile"); setMobileMenu(false); }}>
            <Avatar avatar={me.avatar} size={36} />
            <span style={{ minWidth: 0 }}>
              <strong>@{me.username}</strong>
              <small>{me.role === "admin" ? "Administrator" : "Edit character & profile"}</small>
            </span>
          </button>
        )}
      </aside>
      <div className="workspace">
        <header className="topbar"><div><span className="eyebrow">NOVUS / WORKSPACE</span>
          <h1>{tab === "home" ? "Home feed" : tab === "moderation" ? "Admin dashboard" : tab}</h1></div>
          <div className="topbar-actions">
            {me && (
              <button className="avatar-btn" aria-label="Open profile" onClick={() => { setProfileName(undefined); setTab("profile"); }}>
                <Avatar avatar={me.avatar} size={30} />
              </button>
            )}
            <button className="theme-toggle" onClick={() => setLight(!light)}>{light ? "Dark mode" : "Light mode"}</button>
          </div>
        </header>
      <main className="main-content">
        {verification && <p role="status">{verification}</p>}
        {tab === "home" && <Home onOpen={setTab} onProfile={(name) => { setProfileName(name); setTab("profile"); }} />}
        {tab === "discover" && <Discovery onPropose={(title, id) => {
          setProposalTitle(title); setProposalIssueId(id); setTab("proposal");
        }} />}
        {tab === "profile" && <Social initialName={profileName} />}

        {(tab === "issues" || tab === "releases" || tab === "papers") && (
          <Explore key={tab} feed={tab} initialIssueId={tab === "issues" ? Number(new URLSearchParams(window.location.search).get("issue")) || undefined : undefined}
            ai={{ provider: aiProvider, model: aiModel, key: aiKey }} onPropose={(title, id) => {
            setProposalTitle(title);
            setProposalIssueId(id);
            setTab("proposal");
          }} />
        )}

        {tab === "proposal" && <>
          {publicProposal && <article className="social-card stack" style={{ marginBottom: "1rem" }}>
            <span className="eyebrow">SHARED PROPOSAL</span>
            <h3>{publicProposal.title}</h3>
            <p>{publicProposal.summary}</p>
            <button onClick={() => setPublicProposal(null)}>Close preview</button>
          </article>}
          <ProposalForm key={`${proposalIssueId ?? "custom"}-${proposalTitle}`} initialTitle={proposalTitle} issueId={proposalIssueId}
            aiProvider={aiProvider} aiModel={aiModel} aiKey={aiKey} />
        </>}

        {tab === "squads" && <Squads />}
        {tab === "leaderboard" && <Leaderboard />}
        {tab === "institutions" && <Institutions />}
        {tab === "moderation" && <Moderation />}
        {tab === "channels" && <Channels />}
        {tab === "labs" && <Labs />}
        {tab === "account" && <Account onAdmin={() => setTab("moderation")}
          onProfile={() => { setProfileName(undefined); setTab("profile"); }} />}

        {tab === "settings" && (
          <section style={{ background: "var(--panel)", border: "1px solid var(--border)", padding: "1.25rem", borderRadius: "6px" }}>
            <h2 style={{ marginTop: 0, fontSize: "1rem", color: "var(--cyan)" }}>Settings &amp; AI (BYOK)</h2>
            <div style={{ display: "grid", gap: "0.75rem", maxWidth: "420px" }}>
              <button onClick={() => setLight(!light)}>Switch to {light ? "dark" : "light"} mode</button>
              <label style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <input
                  type="checkbox"
                  checked={reduceMotion}
                  onChange={(e) => setReduceMotion(e.target.checked)}
                />
                Reduce motion (minimizes animations and transitions)
              </label>
              <label><input type="checkbox" checked={highContrast}
                onChange={(e) => setHighContrast(e.target.checked)} /> High contrast</label>
              <label>Text size<select value={fontScale} onChange={(e) => setFontScale(e.target.value)}>
                <option value="100">Default</option><option value="115">Large</option>
                <option value="130">Extra large</option>
              </select></label>

              {aiProvider !== "none" && <>
                <label>Model ID<input value={aiModel} onChange={(e) => setAiModel(e.target.value)} /></label>
                {aiProvider !== "ollama" && <label>API key (this session only)<input type="password" autoComplete="off"
                  value={aiKey} onChange={(e) => setAiKey(e.target.value)} /></label>}
                <p>Use a key with a spending limit. Your issue and constraints are sent to the selected
                  provider when generating with AI. Cloud requests may incur charges.</p>
              </>}

              <label>
                AI Provider:{" "}
                <select
                  value={aiProvider}
                  onChange={(e) => { setAiProvider(e.target.value); setAiKey(""); setAiModel(e.target.value === "openai_compatible" ? "gpt-4o-mini" : ""); setAiStatus(null); }}
                  style={{ background: "var(--bg)", color: "var(--text)", border: "1px solid var(--border)", padding: "0.3rem" }}
                >
                  <option value="none">None (Template mode)</option>
                  <option value="openai_compatible">OpenAI</option>
                  <option value="groq">Groq</option>
                  <option value="openrouter">OpenRouter</option>
                  {customProviders.map((name) => <option key={name} value={name}>{name.slice(7)}</option>)}
                  <option value="gemini">Gemini</option>
                  <option value="anthropic">Claude</option>
                  <option value="ollama">Ollama</option>
                </select>
              </label>

              <button
                onClick={handleTestAi}
                style={{
                  background: "var(--cyan)",
                  color: "#0B0F14",
                  border: "none",
                  padding: "0.5rem 0.9rem",
                  borderRadius: "4px",
                  cursor: "pointer",
                  fontFamily: "inherit",
                  width: "fit-content",
                }}
              >
                Test connection
              </button>
              {aiStatus && <span style={{ color: "var(--muted)" }}>Status: {aiStatus}</span>}
            </div>
          </section>
        )}
      </main>
      <footer><a href="/privacy.html">Privacy policy</a></footer>
      </div>
    </div>
  );
}
