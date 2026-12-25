import { describe, expect, it } from "vitest";
import { similarityPercent } from "./format";

describe("similarityPercent", () => {
  it("formats a bounded similarity score", () => {
    expect(similarityPercent(0.557)).toBe(56);
    expect(similarityPercent(-0.2)).toBe(0);
    expect(similarityPercent(1.2)).toBe(100);
  });
});
