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

type Tab = "home" | "issues" | "releases" | "papers" | "proposal" | "moderation" | "squads" | "channels" | "labs" | "account" | "settings" | "leaderboard" | "institutions";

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
  const [tab, setTab] = useState<Tab>(() => new URLSearchParams(window.location.search).get("tab") === "squads" ? "squads" : "home");
  const [reduceMotion, setReduceMotion] = useReduceMotion();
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
    <div style={{ minHeight: "100vh", padding: "1.5rem", maxWidth: "1040px", margin: "0 auto" }}>
      {!reduceMotion && <div className="scanlines" aria-hidden="true" />}

      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          borderBottom: "1px solid var(--border)",
          paddingBottom: "1rem",
          marginBottom: "1.5rem",
          gap: "1rem",
          flexWrap: "wrap",
        }}
      >
        <div>
          <h1 style={{ margin: 0, color: "var(--cyan)", fontSize: "1.4rem" }}>NOVUS</h1>
          <p style={{ margin: "0.2rem 0 0", color: "var(--muted)", fontSize: "0.85rem" }}>
            $ search issues_ — Where ideas branch
          </p>
        </div>

        <nav style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          {(["home", "issues", "releases", "papers", "proposal", "channels", "labs", "squads", "leaderboard", "institutions", "moderation", "account", "settings"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              style={{
                background: tab === t ? "var(--cyan)" : "var(--panel)",
                color: tab === t ? "#0B0F14" : "var(--text)",
                border: "1px solid var(--border)",
                padding: "0.4rem 0.8rem",
                borderRadius: "4px",
                cursor: "pointer",
                fontFamily: "inherit",
                textTransform: "uppercase",
                fontSize: "0.75rem",
              }}
            >
              {t}
            </button>
          ))}
        </nav>
      </header>

      <main>
        {verification && <p role="status">{verification}</p>}
        {tab === "home" && <Home onOpen={setTab} />}

        {(tab === "issues" || tab === "releases" || tab === "papers") && (
          <Explore key={tab} feed={tab} ai={{ provider: aiProvider, model: aiModel, key: aiKey }} onPropose={(title) => {
            setProposalTitle(title);
            setTab("proposal");
          }} />
        )}

        {tab === "proposal" && <ProposalForm initialTitle={proposalTitle}
          aiProvider={aiProvider} aiModel={aiModel} aiKey={aiKey} />}

        {tab === "squads" && <Squads />}
        {tab === "leaderboard" && <Leaderboard />}
        {tab === "institutions" && <Institutions />}
        {tab === "moderation" && <Moderation />}
        {tab === "channels" && <Channels />}
        {tab === "labs" && <Labs />}
        {tab === "account" && <Account />}

        {tab === "settings" && (
          <section style={{ background: "var(--panel)", border: "1px solid var(--border)", padding: "1.25rem", borderRadius: "6px" }}>
            <h2 style={{ marginTop: 0, fontSize: "1rem", color: "var(--cyan)" }}>Settings &amp; AI (BYOK)</h2>
            <div style={{ display: "grid", gap: "0.75rem", maxWidth: "420px" }}>
              <label style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <input
                  type="checkbox"
                  checked={reduceMotion}
                  onChange={(e) => setReduceMotion(e.target.checked)}
                />
                Reduce motion (disables CRT scanlines)
              </label>

              {aiProvider !== "none" && <>
                <label>Model ID<input value={aiModel} onChange={(e) => setAiModel(e.target.value)} /></label>
                {aiProvider !== "ollama" && <label>API key (this session only)<input type="password" autoComplete="off"
                  value={aiKey} onChange={(e) => setAiKey(e.target.value)} /></label>}
                <p>Cloud AI requests may incur charges on your key. Ollama must be enabled on the server.</p>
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
    </div>
  );
}
