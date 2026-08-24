import { DISEASE_ORDER } from "../src/constants/diseases";
import { argmax, ranked, toProbabilities } from "../src/services/softmax";

describe("toProbabilities", () => {
  it("maps model output onto the taxonomy in index order", () => {
    const probabilities = toProbabilities([0.05, 0.05, 0.05, 0.8, 0.05]);

    expect(probabilities.CBB).toBeCloseTo(0.05);
    expect(probabilities.CMD).toBeCloseTo(0.8);
    expect(Object.keys(probabilities).sort()).toEqual([...DISEASE_ORDER].sort());
  });

  it("renormalises output that quantisation left slightly off unity", () => {
    const probabilities = toProbabilities([0.1, 0.1, 0.1, 0.1, 0.1]);
    const total = DISEASE_ORDER.reduce((sum, code) => sum + probabilities[code], 0);

    expect(total).toBeCloseTo(1.0, 6);
    expect(probabilities.CMD).toBeCloseTo(0.2);
  });

  it("rejects a vector of the wrong length rather than silently misreading it", () => {
    expect(() => toProbabilities([0.5, 0.5])).toThrow(/out of sync/);
  });

  it("rejects invalid scores", () => {
    expect(() => toProbabilities([0.2, 0.2, Number.NaN, 0.2, 0.2])).toThrow(/invalid score/);
    expect(() => toProbabilities([0.2, -0.1, 0.3, 0.3, 0.3])).toThrow(/invalid score/);
    expect(() => toProbabilities([0, 0, 0, 0, 0])).toThrow(/all-zero/);
  });
});

describe("argmax", () => {
  it("returns the most likely class", () => {
    expect(argmax(toProbabilities([0.1, 0.1, 0.1, 0.1, 0.6]))).toBe("Healthy");
    expect(argmax(toProbabilities([0.6, 0.1, 0.1, 0.1, 0.1]))).toBe("CBB");
  });

  it("is stable for a tie, returning the first class in taxonomy order", () => {
    expect(argmax(toProbabilities([0.2, 0.2, 0.2, 0.2, 0.2]))).toBe(DISEASE_ORDER[0]);
  });
});

describe("ranked", () => {
  it("orders classes from most to least likely", () => {
    const order = ranked(toProbabilities([0.05, 0.25, 0.1, 0.5, 0.1])).map((e) => e.code);
    expect(order[0]).toBe("CMD");
    expect(order[1]).toBe("CBSD");
    expect(order).toHaveLength(DISEASE_ORDER.length);
  });
});
