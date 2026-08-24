import { describe, expect, it } from "vitest";

import type { DiseaseCode } from "../src/constants/diseases";
import { formatReport } from "../src/services/report";
import type { ScanRecord } from "../src/services/types";

function record(overrides: Partial<ScanRecord> = {}): ScanRecord {
  const probabilities = {
    CBB: 0.05,
    CBSD: 0.05,
    CGM: 0.05,
    CMD: 0.8,
    Healthy: 0.05,
  } as Record<DiseaseCode, number>;

  return {
    id: "1",
    imageUri: "data:image/jpeg;base64,AAA",
    scannedAt: "2026-08-23T12:00:00.000Z",
    code: "CMD",
    label: "Cassava Mosaic Disease",
    confidence: 0.8,
    probabilities,
    latencyMs: 143,
    demo: false,
    hints: [],
    ...overrides,
  };
}

describe("formatReport", () => {
  it("leads with the diagnosis, the confidence and the latency", () => {
    const report = formatReport(record());
    expect(report).toContain("Diagnosis   : Cassava Mosaic Disease");
    expect(report).toContain("Confidence  : 80.0%");
    expect(report).toContain("Analysed in : 143 ms");
  });

  it("lists every class, most likely first", () => {
    const report = formatReport(record());
    const order = ["Mosaic Disease", "Bacterial Blight", "Brown Streak"];
    const positions = order.map((name) => report.indexOf(name));
    expect(positions[0]).toBeLessThan(positions[1]!);
    expect(positions.every((position) => position >= 0)).toBe(true);
  });

  it("carries the actions and the symptoms into the shared text", () => {
    const report = formatReport(record());
    expect(report).toContain("Uproot and destroy the plant");
    expect(report).toContain("Yellow-and-green mosaic patterning across the leaf");
  });

  it("marks a demo result so it cannot be passed off as a diagnosis", () => {
    expect(formatReport(record({ demo: true }))).toContain("DEMO");
    expect(formatReport(record({ demo: false }))).not.toContain("DEMO");
  });

  it("says what to do differently for a healthy leaf", () => {
    const healthy = formatReport(record({ code: "Healthy", label: "Healthy" }));
    expect(healthy).toContain("Keep it that way:");
    expect(healthy).not.toContain("Do this now:");
  });
});
