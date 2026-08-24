/**
 * The demo backend is not a classifier and must never look like one. What
 * matters is that it is deterministic (the same photo gives the same screen,
 * so the interface can be reviewed) and that it produces a real distribution.
 */

import { describe, expect, it } from "vitest";

import { DISEASE_ORDER } from "../src/constants/diseases";
import { demoClassify } from "../src/services/demoClassifier";
import { INPUT_SIZE } from "../src/services/tensor";

function tensor(seed: number): Float32Array {
  const values = new Float32Array(INPUT_SIZE);
  for (let i = 0; i < values.length; i += 1) {
    values[i] = ((i * seed) % 255) / 255;
  }
  return values;
}

describe("demoClassify", () => {
  it("returns a probability for every class", () => {
    const probabilities = demoClassify(tensor(7));
    expect(Object.keys(probabilities).sort()).toEqual([...DISEASE_ORDER].sort());
  });

  it("returns a distribution that sums to one", () => {
    const probabilities = demoClassify(tensor(11));
    const total = DISEASE_ORDER.reduce((sum, code) => sum + probabilities[code], 0);
    expect(total).toBeCloseTo(1, 6);
  });

  it("gives the same answer for the same image", () => {
    expect(demoClassify(tensor(13))).toEqual(demoClassify(tensor(13)));
  });

  it("gives different answers for different images", () => {
    expect(demoClassify(tensor(13))).not.toEqual(demoClassify(tensor(29)));
  });
});
