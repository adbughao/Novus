export function similarityPercent(score: number): number {
  return Math.round(Math.max(0, Math.min(1, score)) * 100);
}
