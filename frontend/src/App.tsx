import { useState } from "react";
import { apiRequest } from "./api/client";
import { Moderation } from "./components/Moderation";
import { Channels } from "./components/Channels";
import { Labs } from "./components/Labs";
import { Account } from "./components/Account";
import { Explore } from "./components/Explore";
import { ProposalForm } from "./components/ProposalForm";
import { useReduceMotion } from "./hooks/useReduceMotion";

type Tab = "home" | "issues" | "releases" | "papers" | "proposal" | "moderation" | "channels" | "labs" | "account" | "settings";

export function App() {
  const [proposalTitle, setProposalTitle] = useState("");
  const [tab, setTab] = useState<Tab>("home");
  const [reduceMotion, setReduceMotion] = useReduceMotion();
  const [aiProvider, setAiProvider] = useState("none");
  const [aiModel, setAiModel] = useState("gpt-4o-mini");
  const [aiKey, setAiKey] = useState("");
  const [aiStatus, setAiStatus] = useState<string | null>(null);

  async function handleTestAi() {
    setAiStatus("Testing...");
    try {
      const res = await apiRequest<{ ok: boolean }>("/ai/test", {
        method: "POST",
        body: JSON.stringify({ provider: aiProvider, base_url: "https://api.openai.com/v1", model: aiModel }),
      }, aiKey || undefined);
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
          {(["home", "issues", "releases", "papers", "proposal", "channels", "labs", "moderation", "account", "settings"] as Tab[]).map((t) => (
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
        {tab === "home" && (
          <section style={{ background: "var(--panel)", border: "1px solid var(--border)", padding: "1.25rem", borderRadius: "6px" }}>
            <p style={{ marginTop: 0 }}>
              <span style={{ color: "var(--green)" }}>[ OPEN ]</span> Welcome to Novus.
            </p>
            <p style={{ color: "var(--muted)", marginBottom: 0 }}>
              Browse real Issues, compare Stable vs Experimental solutions, and generate feasibility-checked Proposals.
            </p>
          </section>
        )}

        {(tab === "issues" || tab === "releases" || tab === "papers") && (
          <Explore key={tab} feed={tab} onPropose={(title) => {
            setProposalTitle(title);
            setTab("proposal");
          }} />
        )}

        {tab === "proposal" && <ProposalForm initialTitle={proposalTitle}
          aiModel={aiProvider === "openai_compatible" ? aiModel : undefined}
          aiKey={aiProvider === "openai_compatible" ? aiKey : undefined} />}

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

              {aiProvider === "openai_compatible" && <>
                <label>OpenAI model<input value={aiModel} onChange={(e) => setAiModel(e.target.value)} /></label>
                <label>API key (this session only)<input type="password" autoComplete="off"
                  value={aiKey} onChange={(e) => setAiKey(e.target.value)} /></label>
                <p>AI requests may incur charges on your key.</p>
              </>}

              <label>
                AI Provider:{" "}
                <select
                  value={aiProvider}
                  onChange={(e) => setAiProvider(e.target.value)}
                  style={{ background: "var(--bg)", color: "var(--text)", border: "1px solid var(--border)", padding: "0.3rem" }}
                >
                  <option value="none">None (Template mode)</option>
                  <option value="openai_compatible">OpenAI</option>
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
