import { useEffect, useState } from "react";

export function useReduceMotion() {
  const [reduceMotion, setReduceMotion] = useState<boolean>(() => {
    const saved = localStorage.getItem("novus_reduce_motion");
    if (saved !== null) return saved === "true";
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  });

  useEffect(() => {
    localStorage.setItem("novus_reduce_motion", String(reduceMotion));
  }, [reduceMotion]);

  return [reduceMotion, setReduceMotion] as const;
}
