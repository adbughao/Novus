export type HairStyle = "spiky" | "mohawk" | "bob" | "long" | "undercut" | "dreads" | "none";
export type HairColor = "midnight" | "cyan" | "magenta" | "green" | "violet" | "amber" | "silver" | "crimson";
export type SkinTone = "porcelain" | "warm" | "sand" | "honey" | "umber" | "espresso";
export type Eyewear = "eyes" | "visor" | "shades" | "scanner" | "goggles";
export type EyeColor = "cyan" | "magenta" | "green" | "amber" | "violet" | "crimson";
export type Outfit = "jacket" | "hoodie" | "vest" | "coat";
export type Accent = "cyan" | "magenta" | "green" | "amber" | "violet" | "crimson";
export type Accessory = "none" | "headphones" | "mask" | "earpiece" | "collar";
export type Backdrop = "none" | "grid" | "neon" | "halo";

export interface AvatarConfig {
  hair_style: HairStyle;
  hair_color: HairColor;
  skin_tone: SkinTone;
  eyewear: Eyewear;
  eye_color: EyeColor;
  outfit: Outfit;
  accent: Accent;
  accessory: Accessory;
  bg: Backdrop;
}

export const HAIR_COLORS: Record<HairColor, { main: string; light: string; dark: string; label: string }> = {
  midnight: { main: "#1C2436", light: "#3A496B", dark: "#0E131E", label: "Midnight" },
  cyan: { main: "#00D4F0", light: "#8EF6FF", dark: "#007A94", label: "Neon Cyan" },
  magenta: { main: "#FF2E93", light: "#FF92C8", dark: "#9D0E55", label: "Hot Magenta" },
  green: { main: "#2EEB7A", light: "#9EFFC4", dark: "#118A44", label: "Acid Green" },
  violet: { main: "#9A5CFF", light: "#D0B0FF", dark: "#5422A8", label: "Cyber Violet" },
  amber: { main: "#FFB547", light: "#FFE09E", dark: "#A8660C", label: "Solar Amber" },
  silver: { main: "#CBD8EB", light: "#F2F7FF", dark: "#7588A4", label: "Ice Silver" },
  crimson: { main: "#FF3B5C", light: "#FF99AA", dark: "#9B122A", label: "Crimson" },
};

export const SKIN_TONES: Record<SkinTone, { main: string; shade: string; blush: string; label: string }> = {
  porcelain: { main: "#F8D8C2", shade: "#DBA88B", blush: "#F2A59B", label: "Porcelain" },
  warm: { main: "#E6B995", shade: "#C18D68", blush: "#DC8D7B", label: "Warm" },
  sand: { main: "#CFA07A", shade: "#A3724D", blush: "#C57762", label: "Sand" },
  honey: { main: "#B27B52", shade: "#865433", blush: "#A45B46", label: "Honey" },
  umber: { main: "#8A5636", shade: "#603821", blush: "#7A402E", label: "Umber" },
  espresso: { main: "#5C3824", shade: "#3B2214", blush: "#4F2B1D", label: "Espresso" },
};

export const NEON_COLORS: Record<Accent, { main: string; light: string; dark: string; label: string }> = {
  cyan: { main: "#00E5FF", light: "#9EF8FF", dark: "#00738A", label: "Cyan" },
  magenta: { main: "#FF2E93", light: "#FF94C9", dark: "#8C0E4D", label: "Magenta" },
  green: { main: "#39FF88", light: "#A6FFC8", dark: "#128542", label: "Green" },
  amber: { main: "#FFC447", light: "#FFE39F", dark: "#996508", label: "Amber" },
  violet: { main: "#A889FF", light: "#D7C8FF", dark: "#5638B5", label: "Violet" },
  crimson: { main: "#FF4263", light: "#FF9EAF", dark: "#8F152A", label: "Crimson" },
};

export const DEFAULT_AVATAR: AvatarConfig = {
  hair_style: "spiky",
  hair_color: "cyan",
  skin_tone: "warm",
  eyewear: "visor",
  eye_color: "cyan",
  outfit: "jacket",
  accent: "cyan",
  accessory: "none",
  bg: "grid",
};

const SKIN_ID_ACCENT: Record<number, Accent> = {
  1: "cyan",
  2: "magenta",
  3: "green",
  4: "amber",
  5: "violet",
};

export function resolveAvatar(raw?: Partial<AvatarConfig> | null, skinId?: number | null): AvatarConfig {
  const accentFallback = (skinId && SKIN_ID_ACCENT[skinId]) || DEFAULT_AVATAR.accent;
  const r = raw && typeof raw === "object" ? raw : {};
  return {
    hair_style: r.hair_style && r.hair_style in HAIR_STYLE_LIST_MAP ? r.hair_style : DEFAULT_AVATAR.hair_style,
    hair_color: r.hair_color && r.hair_color in HAIR_COLORS ? r.hair_color : DEFAULT_AVATAR.hair_color,
    skin_tone: r.skin_tone && r.skin_tone in SKIN_TONES ? r.skin_tone : DEFAULT_AVATAR.skin_tone,
    eyewear: r.eyewear && r.eyewear in EYEWEAR_MAP ? r.eyewear : DEFAULT_AVATAR.eyewear,
    eye_color: r.eye_color && r.eye_color in NEON_COLORS ? r.eye_color : accentFallback,
    outfit: r.outfit && r.outfit in OUTFIT_MAP ? r.outfit : DEFAULT_AVATAR.outfit,
    accent: r.accent && r.accent in NEON_COLORS ? r.accent : accentFallback,
    accessory: r.accessory && r.accessory in ACCESSORY_MAP ? r.accessory : DEFAULT_AVATAR.accessory,
    bg: r.bg && r.bg in BACKDROP_MAP ? r.bg : DEFAULT_AVATAR.bg,
  };
}

const HAIR_STYLE_LIST_MAP = { spiky: 1, mohawk: 1, bob: 1, long: 1, undercut: 1, dreads: 1, none: 1 };
const EYEWEAR_MAP = { eyes: 1, visor: 1, shades: 1, scanner: 1, goggles: 1 };
const OUTFIT_MAP = { jacket: 1, hoodie: 1, vest: 1, coat: 1 };
const ACCESSORY_MAP = { none: 1, headphones: 1, mask: 1, earpiece: 1, collar: 1 };
const BACKDROP_MAP = { none: 1, grid: 1, neon: 1, halo: 1 };

export function Avatar({
  avatar,
  skin = 1,
  size = 44,
  className = "",
  label,
}: {
  avatar?: Partial<AvatarConfig> | null;
  skin?: number | null;
  size?: number;
  className?: string;
  label?: string;
}) {
  const cfg = resolveAvatar(avatar, skin);
  const hair = HAIR_COLORS[cfg.hair_color];
  const skinCol = SKIN_TONES[cfg.skin_tone];
  const eyeCol = NEON_COLORS[cfg.eye_color];
  const acc = NEON_COLORS[cfg.accent];

  return (
    <svg
      viewBox="0 0 32 32"
      width={size}
      height={size}
      className={`pixel-avatar ${className}`.trim()}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      shapeRendering="crispEdges"
      style={{ imageRendering: "pixelated", flexShrink: 0 }}
    >
      {/* Backdrop */}
      {cfg.bg !== "none" && <rect x="0" y="0" width="32" height="32" fill="#0D121B" />}
      {cfg.bg === "grid" && (
        <g fill="#1B283B">
          <rect x="0" y="8" width="32" height="1" />
          <rect x="0" y="16" width="32" height="1" />
          <rect x="0" y="24" width="32" height="1" />
          <rect x="8" y="0" width="1" height="32" />
          <rect x="16" y="0" width="1" height="32" />
          <rect x="24" y="0" width="1" height="32" />
          <rect x="0" y="30" width="32" height="2" fill={acc.dark} opacity="0.5" />
        </g>
      )}
      {cfg.bg === "neon" && (
        <g>
          <rect x="0" y="0" width="32" height="32" fill="#101522" />
          <rect x="1" y="1" width="5" height="1" fill={acc.main} />
          <rect x="1" y="1" width="1" height="5" fill={acc.main} />
          <rect x="26" y="1" width="5" height="1" fill={eyeCol.main} />
          <rect x="30" y="1" width="1" height="5" fill={eyeCol.main} />
          <rect x="1" y="30" width="5" height="1" fill={eyeCol.main} />
          <rect x="1" y="26" width="1" height="5" fill={eyeCol.main} />
          <rect x="26" y="30" width="5" height="1" fill={acc.main} />
          <rect x="30" y="26" width="1" height="5" fill={acc.main} />
        </g>
      )}
      {cfg.bg === "halo" && (
        <g>
          <rect x="8" y="2" width="16" height="2" fill={acc.main} />
          <rect x="5" y="4" width="3" height="2" fill={acc.main} />
          <rect x="24" y="4" width="3" height="2" fill={acc.main} />
          <rect x="4" y="6" width="2" height="9" fill={acc.dark} />
          <rect x="26" y="6" width="2" height="9" fill={acc.dark} />
          <rect x="5" y="15" width="3" height="2" fill={acc.main} opacity="0.65" />
          <rect x="24" y="15" width="3" height="2" fill={acc.main} opacity="0.65" />
        </g>
      )}

      {/* Back hair layer (behind head & shoulders) */}
      {cfg.hair_style === "long" && (
        <g>
          <rect x="7" y="7" width="18" height="16" fill={hair.dark} />
          <rect x="8" y="8" width="16" height="18" fill={hair.main} />
          <rect x="7" y="14" width="3" height="12" fill={hair.dark} />
          <rect x="22" y="14" width="3" height="12" fill={hair.dark} />
          <rect x="9" y="19" width="2" height="5" fill={hair.light} />
        </g>
      )}
      {cfg.hair_style === "bob" && (
        <g>
          <rect x="8" y="6" width="16" height="13" fill={hair.dark} />
          <rect x="9" y="7" width="14" height="11" fill={hair.main} />
        </g>
      )}
      {cfg.hair_style === "dreads" && (
        <g>
          <rect x="7" y="8" width="3" height="15" fill={hair.dark} />
          <rect x="22" y="8" width="3" height="15" fill={hair.dark} />
          <rect x="8" y="9" width="2" height="13" fill={hair.main} />
          <rect x="22" y="9" width="2" height="13" fill={hair.main} />
          <rect x="7" y="18" width="2" height="1" fill={acc.main} />
          <rect x="23" y="20" width="2" height="1" fill={acc.main} />
          <rect x="7" y="22" width="3" height="1" fill={eyeCol.main} />
        </g>
      )}

      {/* Outfit & Shoulders */}
      <g>
        {/* Base arms & torso outline */}
        <rect x="7" y="22" width="18" height="10" fill="#171E2C" />
        <rect x="5" y="24" width="3" height="8" fill="#171E2C" />
        <rect x="24" y="24" width="3" height="8" fill="#171E2C" />

        {cfg.outfit === "jacket" && (
          <>
            <rect x="8" y="22" width="16" height="10" fill="#1F293B" />
            <rect x="6" y="24" width="3" height="8" fill="#182030" />
            <rect x="23" y="24" width="3" height="8" fill="#182030" />
            {/* Inner cyber tee */}
            <rect x="13" y="22" width="6" height="10" fill="#101622" />
            <rect x="14" y="24" width="4" height="1" fill={acc.main} />
            <rect x="15" y="26" width="2" height="1" fill={acc.light} />
            {/* High moto collar & trim */}
            <rect x="9" y="21" width="4" height="3" fill={acc.dark} />
            <rect x="19" y="21" width="4" height="3" fill={acc.dark} />
            <rect x="10" y="21" width="3" height="1" fill={acc.main} />
            <rect x="19" y="21" width="3" height="1" fill={acc.main} />
            {/* Shoulder neon stripes */}
            <rect x="6" y="25" width="2" height="2" fill={acc.main} />
            <rect x="24" y="25" width="2" height="2" fill={acc.main} />
            <rect x="11" y="24" width="1" height="8" fill={acc.main} opacity="0.7" />
            <rect x="20" y="24" width="1" height="8" fill={acc.main} opacity="0.7" />
          </>
        )}

        {cfg.outfit === "hoodie" && (
          <>
            <rect x="8" y="22" width="16" height="10" fill="#232D40" />
            <rect x="6" y="24" width="3" height="8" fill="#1B2434" />
            <rect x="23" y="24" width="3" height="8" fill="#1B2434" />
            {/* Hood fold behind neck */}
            <rect x="9" y="20" width="14" height="3" fill={acc.dark} />
            <rect x="10" y="21" width="12" height="2" fill="#2D3952" />
            {/* Neon drawstrings & pocket */}
            <rect x="13" y="23" width="1" height="4" fill={acc.main} />
            <rect x="18" y="23" width="1" height="4" fill={acc.main} />
            <rect x="11" y="29" width="10" height="3" fill="#1A2233" />
            <rect x="12" y="29" width="8" height="1" fill={acc.main} opacity="0.6" />
          </>
        )}

        {cfg.outfit === "vest" && (
          <>
            {/* Dark undershirt */}
            <rect x="6" y="24" width="20" height="8" fill="#161C27" />
            {/* Utility vest */}
            <rect x="9" y="22" width="14" height="10" fill="#2A3548" />
            <rect x="10" y="22" width="2" height="10" fill="#1D2636" />
            <rect x="20" y="22" width="2" height="10" fill="#1D2636" />
            {/* Diagonal tech strap */}
            <rect x="10" y="23" width="2" height="2" fill={acc.main} />
            <rect x="12" y="25" width="2" height="2" fill={acc.main} />
            <rect x="14" y="27" width="2" height="2" fill={acc.light} />
            <rect x="16" y="29" width="2" height="2" fill={acc.main} />
            {/* LED pips */}
            <rect x="19" y="25" width="1" height="1" fill={eyeCol.main} />
            <rect x="19" y="27" width="1" height="1" fill={acc.main} />
          </>
        )}

        {cfg.outfit === "coat" && (
          <>
            {/* Futuristic lab coat */}
            <rect x="8" y="22" width="16" height="10" fill="#DCE5F2" />
            <rect x="6" y="24" width="3" height="8" fill="#B8C7DC" />
            <rect x="23" y="24" width="3" height="8" fill="#B8C7DC" />
            {/* Inner dark shirt */}
            <rect x="13" y="22" width="6" height="10" fill="#182233" />
            <rect x="14" y="23" width="4" height="1" fill={acc.main} />
            {/* Lapels */}
            <rect x="11" y="22" width="2" height="5" fill="#B8C7DC" />
            <rect x="19" y="22" width="2" height="5" fill="#B8C7DC" />
            {/* Neon pocket badge */}
            <rect x="20" y="26" width="3" height="2" fill={acc.main} />
            <rect x="21" y="26" width="1" height="1" fill="#FFFFFF" />
          </>
        )}
      </g>

      {/* Neck */}
      <rect x="13" y="19" width="6" height="3" fill={skinCol.shade} />
      <rect x="14" y="20" width="4" height="2" fill={skinCol.main} />

      {/* Head & Ears */}
      <rect x="9" y="12" width="1" height="3" fill={skinCol.shade} />
      <rect x="22" y="12" width="1" height="3" fill={skinCol.shade} />
      <rect x="10" y="7" width="12" height="12" fill={skinCol.main} />
      <rect x="11" y="19" width="10" height="1" fill={skinCol.shade} />
      {/* Subtle face shading */}
      <rect x="21" y="9" width="1" height="10" fill={skinCol.shade} opacity="0.55" />
      <rect x="11" y="16" width="1" height="1" fill={skinCol.blush} opacity="0.7" />
      <rect x="20" y="16" width="1" height="1" fill={skinCol.blush} opacity="0.7" />
      {/* Mouth */}
      <rect x="14" y="17" width="4" height="1" fill={skinCol.shade} />

      {/* Shaved neural implant seam when hair_style is none */}
      {cfg.hair_style === "none" && (
        <g>
          <rect x="12" y="7" width="8" height="1" fill={skinCol.shade} opacity="0.5" />
          <rect x="19" y="9" width="2" height="1" fill={acc.main} />
          <rect x="20" y="10" width="1" height="2" fill={acc.dark} />
        </g>
      )}

      {/* Eyes / Cyberware Eyewear */}
      {cfg.eyewear === "eyes" && (
        <g>
          <rect x="12" y="11" width="3" height="1" fill={hair.dark} />
          <rect x="17" y="11" width="3" height="1" fill={hair.dark} />
          <rect x="12" y="13" width="3" height="2" fill="#FFFFFF" />
          <rect x="17" y="13" width="3" height="2" fill="#FFFFFF" />
          <rect x="13" y="13" width="2" height="2" fill="#101724" />
          <rect x="18" y="13" width="2" height="2" fill="#101724" />
          <rect x="13" y="13" width="1" height="1" fill={eyeCol.main} />
          <rect x="18" y="13" width="1" height="1" fill={eyeCol.main} />
        </g>
      )}
      {cfg.eyewear === "visor" && (
        <g>
          <rect x="9" y="12" width="14" height="3" fill="#0B0F17" />
          <rect x="10" y="12" width="12" height="2" fill={eyeCol.dark} />
          <rect x="10" y="13" width="12" height="1" fill={eyeCol.main} />
          <rect x="11" y="12" width="3" height="1" fill={eyeCol.light} />
          <rect x="18" y="12" width="2" height="1" fill="#FFFFFF" opacity="0.7" />
        </g>
      )}
      {cfg.eyewear === "shades" && (
        <g>
          <rect x="10" y="12" width="12" height="1" fill={eyeCol.main} />
          <rect x="10" y="13" width="5" height="2" fill="#0B0F17" />
          <rect x="17" y="13" width="5" height="2" fill="#0B0F17" />
          <rect x="15" y="13" width="2" height="1" fill="#1F293B" />
          <rect x="11" y="13" width="1" height="1" fill={eyeCol.light} />
          <rect x="18" y="13" width="1" height="1" fill={eyeCol.light} />
        </g>
      )}
      {cfg.eyewear === "scanner" && (
        <g>
          <rect x="12" y="13" width="2" height="2" fill="#101724" />
          <rect x="12" y="13" width="1" height="1" fill="#FFFFFF" />
          <rect x="16" y="12" width="6" height="3" fill="#162032" />
          <rect x="17" y="13" width="4" height="1" fill={eyeCol.main} />
          <rect x="18" y="13" width="1" height="1" fill="#FFFFFF" />
          <rect x="22" y="13" width="2" height="1" fill={eyeCol.dark} />
        </g>
      )}
      {cfg.eyewear === "goggles" && (
        <g>
          <rect x="9" y="12" width="14" height="1" fill="#2A3446" />
          <rect x="10" y="11" width="5" height="4" fill="#2A3446" />
          <rect x="17" y="11" width="5" height="4" fill="#2A3446" />
          <rect x="11" y="12" width="3" height="2" fill={eyeCol.main} />
          <rect x="18" y="12" width="3" height="2" fill={eyeCol.main} />
          <rect x="11" y="12" width="1" height="1" fill="#FFFFFF" opacity="0.8" />
          <rect x="18" y="12" width="1" height="1" fill="#FFFFFF" opacity="0.8" />
          <rect x="15" y="12" width="2" height="2" fill="#101724" />
        </g>
      )}

      {/* Front hair layer */}
      {cfg.hair_style === "spiky" && (
        <g>
          <rect x="10" y="6" width="12" height="4" fill={hair.main} />
          <rect x="9" y="7" width="2" height="5" fill={hair.dark} />
          <rect x="21" y="7" width="2" height="4" fill={hair.dark} />
          <rect x="10" y="3" width="3" height="3" fill={hair.main} />
          <rect x="14" y="2" width="4" height="4" fill={hair.main} />
          <rect x="19" y="4" width="3" height="2" fill={hair.main} />
          <rect x="15" y="2" width="2" height="2" fill={hair.light} />
          <rect x="11" y="4" width="1" height="2" fill={hair.light} />
          <rect x="12" y="9" width="2" height="2" fill={hair.dark} />
          <rect x="17" y="9" width="3" height="1" fill={hair.main} />
        </g>
      )}
      {cfg.hair_style === "mohawk" && (
        <g>
          <rect x="10" y="6" width="12" height="3" fill="#1B2230" />
          <rect x="13" y="1" width="6" height="8" fill={hair.main} />
          <rect x="14" y="1" width="3" height="4" fill={hair.light} />
          <rect x="12" y="3" width="1" height="5" fill={hair.dark} />
          <rect x="19" y="3" width="1" height="5" fill={hair.dark} />
          <rect x="15" y="0" width="2" height="1" fill={hair.light} />
        </g>
      )}
      {cfg.hair_style === "bob" && (
        <g>
          <rect x="9" y="5" width="14" height="5" fill={hair.main} />
          <rect x="10" y="5" width="9" height="1" fill={hair.light} />
          <rect x="8" y="8" width="2" height="9" fill={hair.main} />
          <rect x="22" y="8" width="2" height="9" fill={hair.main} />
          <rect x="10" y="9" width="5" height="2" fill={hair.dark} />
          <rect x="17" y="9" width="5" height="1" fill={hair.dark} />
        </g>
      )}
      {cfg.hair_style === "long" && (
        <g>
          <rect x="9" y="4" width="14" height="6" fill={hair.main} />
          <rect x="11" y="4" width="8" height="2" fill={hair.light} />
          <rect x="9" y="8" width="2" height="11" fill={hair.main} />
          <rect x="21" y="8" width="2" height="11" fill={hair.main} />
          <rect x="11" y="9" width="3" height="2" fill={hair.dark} />
          <rect x="18" y="9" width="3" height="2" fill={hair.main} />
        </g>
      )}
      {cfg.hair_style === "undercut" && (
        <g>
          <rect x="9" y="6" width="14" height="3" fill="#182030" />
          <rect x="8" y="4" width="13" height="4" fill={hair.main} />
          <rect x="9" y="4" width="7" height="2" fill={hair.light} />
          <rect x="8" y="7" width="4" height="4" fill={hair.dark} />
          <rect x="11" y="8" width="4" height="2" fill={hair.main} />
          <rect x="19" y="8" width="2" height="1" fill={acc.main} />
        </g>
      )}
      {cfg.hair_style === "dreads" && (
        <g>
          <rect x="9" y="4" width="14" height="6" fill={hair.main} />
          <rect x="10" y="4" width="2" height="6" fill={hair.dark} />
          <rect x="14" y="4" width="2" height="6" fill={hair.dark} />
          <rect x="18" y="4" width="2" height="6" fill={hair.dark} />
          <rect x="12" y="4" width="2" height="3" fill={hair.light} />
          <rect x="16" y="4" width="2" height="3" fill={hair.light} />
        </g>
      )}

      {/* Accessories */}
      {cfg.accessory === "headphones" && (
        <g>
          <rect x="8" y="5" width="1" height="7" fill="#2A3446" />
          <rect x="23" y="5" width="1" height="7" fill="#2A3446" />
          <rect x="9" y="3" width="14" height="2" fill="#2A3446" />
          <rect x="11" y="3" width="10" height="1" fill={acc.main} />
          <rect x="6" y="11" width="3" height="6" fill="#171E2C" />
          <rect x="23" y="11" width="3" height="6" fill="#171E2C" />
          <rect x="7" y="12" width="1" height="4" fill={acc.main} />
          <rect x="24" y="12" width="1" height="4" fill={acc.main} />
        </g>
      )}
      {cfg.accessory === "mask" && (
        <g>
          <rect x="10" y="15" width="12" height="4" fill="#161D2B" />
          <rect x="11" y="16" width="10" height="2" fill="#243045" />
          <rect x="12" y="17" width="2" height="1" fill={acc.main} />
          <rect x="18" y="17" width="2" height="1" fill={acc.main} />
          <rect x="15" y="16" width="2" height="2" fill="#101520" />
        </g>
      )}
      {cfg.accessory === "earpiece" && (
        <g>
          <rect x="22" y="12" width="2" height="4" fill="#182030" />
          <rect x="23" y="13" width="1" height="2" fill={acc.main} />
          <rect x="19" y="16" width="4" height="1" fill="#2A3446" />
          <rect x="18" y="16" width="1" height="1" fill={eyeCol.main} />
        </g>
      )}
      {cfg.accessory === "collar" && (
        <g>
          <rect x="11" y="19" width="10" height="2" fill="#111722" />
          <rect x="12" y="20" width="8" height="1" fill={acc.main} />
          <rect x="15" y="20" width="2" height="1" fill="#FFFFFF" />
        </g>
      )}
    </svg>
  );
}
