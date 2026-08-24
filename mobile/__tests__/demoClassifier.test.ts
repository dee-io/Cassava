import { DISEASE_ORDER } from "../src/constants/diseases";
import { demoClassify } from "../src/services/demoClassifier";
import { INPUT_SIZE } from "../src/services/tensor";

function tensorFrom(seed: number): Float32Array {
  const tensor = new Float32Array(INPUT_SIZE);
  for (let i = 0; i < tensor.length; i += 1) {
    tensor[i] = ((i * seed) % 255) / 255;
  }
  return tensor;
}

describe("demoClassify", () => {
  it("returns a normalised distribution over all five classes", () => {
    const probabilities = demoClassify(tensorFrom(3));
    const total = DISEASE_ORDER.reduce((sum, code) => sum + probabilities[code], 0);

    expect(total).toBeCloseTo(1.0, 6);
    expect(DISEASE_ORDER.every((code) => probabilities[code] >= 0)).toBe(true);
  });

  it("is deterministic, so the same image always shows the same screen", () => {
    expect(demoClassify(tensorFrom(7))).toEqual(demoClassify(tensorFrom(7)));
  });

  it("distinguishes different images", () => {
    expect(demoClassify(tensorFrom(11))).not.toEqual(demoClassify(tensorFrom(23)));
  });
});
