import { useState } from "react";
import { apiRequest } from "../api/client";
import {
  Avatar,
  HAIR_COLORS,
  NEON_COLORS,
  SKIN_TONES,
  resolveAvatar,
  type Accent,
  type Accessory,
  type AvatarConfig,
  type Backdrop,
  type EyeColor,
  type Eyewear,
  type HairColor,
  type HairStyle,
  type Outfit,
  type SkinTone,
} from "./Avatar";

const HAIR_STYLES: { id: HairStyle; label: string }[] = [
  { id: "spiky", label: "Spiky" },
  { id: "mohawk", label: "Mohawk" },
  { id: "bob", label: "Tech Bob" },
  { id: "long", label: "Long" },
  { id: "undercut", label: "Undercut" },
  { id: "dreads", label: "Braids" },
  { id: "none", label: "Neural Shave" },
];

const EYEWEAR_OPTS: { id: Eyewear; label: string }[] = [
  { id: "visor", label: "Cyber Visor" },
  { id: "shades", label: "Shades" },
  { id: "scanner", label: "HUD Scanner" },
  { id: "goggles", label: "Goggles" },
  { id: "eyes", label: "Classic Eyes" },
];

const OUTFITS: { id: Outfit; label: string }[] = [
  { id: "jacket", label: "Moto Jacket" },
  { id: "hoodie", label: "Tech Hoodie" },
  { id: "vest", label: "Hacker Vest" },
  { id: "coat", label: "Lab Coat" },
];

const ACCESSORIES: { id: Accessory; label: string }[] = [
  { id: "none", label: "None" },
  { id: "headphones", label: "Headset" },
  { id: "mask", label: "Cyber Mask" },
  { id: "earpiece", label: "Earpiece" },
  { id: "collar", label: "LED Collar" },
];

const BACKDROPS: { id: Backdrop; label: string }[] = [
  { id: "grid", label: "Grid" },
  { id: "neon", label: "Corner Glow" },
  { id: "halo", label: "Halo" },
  { id: "none", label: "Clear" },
];

const pick = <T,>(arr: T[]): T => arr[Math.floor(Math.random() * arr.length)];

export function AvatarBuilder({
  initial,
  onSaved,
}: {
  initial?: Partial<AvatarConfig> | null;
  onSaved?: (cfg: AvatarConfig) => void;
}) {
  const [cfg, setCfg] = useState<AvatarConfig>(() => resolveAvatar(initial));
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  function set<K extends keyof AvatarConfig>(key: K, value: AvatarConfig[K]) {
    setCfg((old) => ({ ...old, [key]: value }));
    setStatus("");
  }

  function randomize() {
    setCfg({
      hair_style: pick(HAIR_STYLES).id,
      hair_color: pick(Object.keys(HAIR_COLORS) as HairColor[]),
      skin_tone: pick(Object.keys(SKIN_TONES) as SkinTone[]),
      eyewear: pick(EYEWEAR_OPTS).id,
      eye_color: pick(Object.keys(NEON_COLORS) as EyeColor[]),
      outfit: pick(OUTFITS).id,
      accent: pick(Object.keys(NEON_COLORS) as Accent[]),
      accessory: pick(ACCESSORIES).id,
      bg: pick(BACKDROPS).id,
    });
    setStatus("Randomized — click Save character to keep it.");
  }

  async function save() {
    setBusy(true);
    setStatus("");
    try {
      const res = await apiRequest<{ ok: boolean; avatar: AvatarConfig }>("/social/avatar", {
        method: "PATCH",
        body: JSON.stringify(cfg),
      });
      setStatus("Character saved.");
      window.dispatchEvent(new Event("novus-session"));
      onSaved?.(res.avatar);
    } catch {
      setStatus("Sign in to save your character.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="avatar-builder">
      <div className="avatar-stage">
        <div className="avatar-preview-frame">
          <Avatar avatar={cfg} size={136} label="Your cyberpunk pixel character preview" />
        </div>
        <div className="actions">
          <button type="button" onClick={randomize}>Randomize</button>
          <button type="button" className="primary" disabled={busy} onClick={() => void save()}>
            {busy ? "Saving…" : "Save character"}
          </button>
        </div>
        {status && <small role="status">{status}</small>}
      </div>

      <div className="avatar-controls stack">
        <div className="control-group">
          <span className="control-label">Hair style</span>
          <div className="chip-row">
            {HAIR_STYLES.map((opt) => (
              <button
                key={opt.id}
                type="button"
                className={cfg.hair_style === opt.id ? "chip active" : "chip"}
                onClick={() => set("hair_style", opt.id)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Hair color</span>
          <div className="swatch-row">
            {(Object.entries(HAIR_COLORS) as [HairColor, { main: string; label: string }][]).map(([id, c]) => (
              <button
                key={id}
                type="button"
                title={c.label}
                aria-label={`Hair color ${c.label}`}
                aria-pressed={cfg.hair_color === id}
                className={cfg.hair_color === id ? "swatch active" : "swatch"}
                style={{ backgroundColor: c.main }}
                onClick={() => set("hair_color", id)}
              />
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Skin tone</span>
          <div className="swatch-row">
            {(Object.entries(SKIN_TONES) as [SkinTone, { main: string; label: string }][]).map(([id, c]) => (
              <button
                key={id}
                type="button"
                title={c.label}
                aria-label={`Skin tone ${c.label}`}
                aria-pressed={cfg.skin_tone === id}
                className={cfg.skin_tone === id ? "swatch active" : "swatch"}
                style={{ backgroundColor: c.main }}
                onClick={() => set("skin_tone", id)}
              />
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Eyes &amp; cyberware</span>
          <div className="chip-row">
            {EYEWEAR_OPTS.map((opt) => (
              <button
                key={opt.id}
                type="button"
                className={cfg.eyewear === opt.id ? "chip active" : "chip"}
                onClick={() => set("eyewear", opt.id)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Eye / visor glow</span>
          <div className="swatch-row">
            {(Object.entries(NEON_COLORS) as [EyeColor, { main: string; label: string }][]).map(([id, c]) => (
              <button
                key={id}
                type="button"
                title={c.label}
                aria-label={`Eye glow ${c.label}`}
                aria-pressed={cfg.eye_color === id}
                className={cfg.eye_color === id ? "swatch active" : "swatch"}
                style={{ backgroundColor: c.main }}
                onClick={() => set("eye_color", id)}
              />
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Outfit</span>
          <div className="chip-row">
            {OUTFITS.map((opt) => (
              <button
                key={opt.id}
                type="button"
                className={cfg.outfit === opt.id ? "chip active" : "chip"}
                onClick={() => set("outfit", opt.id)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Outfit neon trim</span>
          <div className="swatch-row">
            {(Object.entries(NEON_COLORS) as [Accent, { main: string; label: string }][]).map(([id, c]) => (
              <button
                key={id}
                type="button"
                title={c.label}
                aria-label={`Outfit trim ${c.label}`}
                aria-pressed={cfg.accent === id}
                className={cfg.accent === id ? "swatch active" : "swatch"}
                style={{ backgroundColor: c.main }}
                onClick={() => set("accent", id)}
              />
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Accessory</span>
          <div className="chip-row">
            {ACCESSORIES.map((opt) => (
              <button
                key={opt.id}
                type="button"
                className={cfg.accessory === opt.id ? "chip active" : "chip"}
                onClick={() => set("accessory", opt.id)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="control-group">
          <span className="control-label">Backdrop</span>
          <div className="chip-row">
            {BACKDROPS.map((opt) => (
              <button
                key={opt.id}
                type="button"
                className={cfg.bg === opt.id ? "chip active" : "chip"}
                onClick={() => set("bg", opt.id)}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
