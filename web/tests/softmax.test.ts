import { describe, expect, it } from "vitest";

import { DISEASE_ORDER } from "../src/constants/diseases";
import { argmax, ranked, toProbabilities } from "../src/services/softmax";

describe("toProbabilities", () => {
  it("maps the score vector onto the taxonomy positionally", () => {
    const probabilities = toProbabilities([0.1, 0.2, 0.3, 0.15, 0.25]);
    expect(probabilities.CBB).toBeCloseTo(0.1, 6);
    expect(probabilities.CGM).toBeCloseTo(0.3, 6);
    expect(probabilities.Healthy).toBeCloseTo(0.25, 6);
  });

  it("renormalises a distribution that quantisation left off unity", () => {
    const probabilities = toProbabilities([0.2, 0.2, 0.2, 0.2, 0.16]);
    const total = DISEASE_ORDER.reduce((sum, code) => sum + probabilities[code], 0);
    expect(total).toBeCloseTo(1, 6);
  });

  it("rejects an output vector of the wrong length", () => {
    expect(() => toProbabilities([0.5, 0.5])).toThrow(/out of sync/);
  });

  it("rejects negative and non-finite scores", () => {
    expect(() => toProbabilities([0.5, -0.1, 0.2, 0.2, 0.2])).toThrow(/invalid score/);
    expect(() => toProbabilities([0.5, Number.NaN, 0.2, 0.2, 0.2])).toThrow(/invalid score/);
  });

  it("rejects an all-zero vector rather than dividing by zero", () => {
    expect(() => toProbabilities([0, 0, 0, 0, 0])).toThrow(/all-zero/);
  });
});

describe("argmax and ranked", () => {
  const probabilities = toProbabilities([0.05, 0.55, 0.1, 0.2, 0.1]);

  it("picks the winning class", () => {
    expect(argmax(probabilities)).toBe("CBSD");
  });

  it("orders the classes from most to least likely", () => {
    expect(ranked(probabilities).map((entry) => entry.code)).toEqual([
      "CBSD",
      "CMD",
      "CGM",
      "Healthy",
      "CBB",
    ]);
  });

  it("returns every class, so the screen can show the full distribution", () => {
    expect(ranked(probabilities)).toHaveLength(DISEASE_ORDER.length);
  });
});
