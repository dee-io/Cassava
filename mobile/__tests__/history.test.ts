import { summarise } from "../src/services/history";
import { toProbabilities } from "../src/services/softmax";
import type { DiseaseCode } from "../src/constants/diseases";
import type { ScanRecord } from "../src/services/types";

function record(code: DiseaseCode): ScanRecord {
  const probabilities = toProbabilities([0.02, 0.02, 0.02, 0.02, 0.92]);
  return {
    id: `${code}-${Math.random()}`,
    imageUri: "file:///leaf.jpg",
    scannedAt: "2026-08-23T14:12:00.000Z",
    code,
    label: code,
    confidence: 0.92,
    probabilities,
    latencyMs: 330,
    demo: false,
  };
}

describe("summarise", () => {
  it("counts healthy against diseased", () => {
    const stats = summarise([
      record("CMD"), record("Healthy"), record("CBB"), record("Healthy"),
    ]);

    expect(stats.total).toBe(4);
    expect(stats.healthy).toBe(2);
    expect(stats.diseased).toBe(2);
  });

  it("handles an empty history", () => {
    expect(summarise([])).toEqual({ total: 0, healthy: 0, diseased: 0 });
  });

  it("always splits the total between the two buckets", () => {
    const records = [record("CGM"), record("CBSD"), record("Healthy")];
    const stats = summarise(records);
    expect(stats.healthy + stats.diseased).toBe(stats.total);
  });
});
