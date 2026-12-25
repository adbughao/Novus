export function Avatar({ skin = 1, size = 48 }: { skin?: number | null; size?: number }) {
  const color = skin === 2 ? "#FF2E93" : skin === 3 ? "#39FF88" : skin === 4 ? "#FFB547" : skin === 5 ? "#A889FF" : "#00E5FF";
  return <svg viewBox="0 0 32 32" width={size} height={size} aria-hidden="true"
    style={{ imageRendering: "pixelated" }} shapeRendering="crispEdges">
    <path fill="#263343" d="M10 3h12v3h3v12h-3v3H10v-3H7V6h3z" />
    <path fill="#E6B995" d="M10 8h12v9h-3v3h-6v-3h-3z" />
    <path fill="#121923" d="M10 6h12v4h-3V8h-6v3h-3zM12 12h2v2h-2zM18 12h2v2h-2z" />
    <path fill={color} d="M9 20h14v3h3v6h-5v-4h-2v4h-6v-4h-2v4H6v-6h3z" />
    <path fill="#526477" d="M11 28h5v3h-6v-2h1zM17 28h5v1h1v2h-6z" />
  </svg>;
}
