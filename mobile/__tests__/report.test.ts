import { formatReport } from "../src/services/report";
import { toProbabilities } from "../src/services/softmax";
import type { ScanRecord } from "../src/services/types";

function makeRecord(overrides: Partial<ScanRecord> = {}): ScanRecord {
  const probabilities = toProbabilities([0.02, 0.03, 0.02, 0.9, 0.03]);
  return {
    id: "scan-1",
    imageUri: "file:///leaf.jpg",
    scannedAt: "2026-03-01T09:30:00.000Z",
    code: "CMD",
    label: "Cassava Mosaic Disease",
    confidence: probabilities.CMD,
    probabilities,
    latencyMs: 312,
    demo: false,
    ...overrides,
  };
}

describe("formatReport", () => {
  it("reports the diagnosis, confidence and timing", () => {
    const report = formatReport(makeRecord());

    expect(report).toContain("Cassava Mosaic Disease");
    expect(report).toContain("90.0%");
    expect(report).toContain("312 ms");
  });

  it("lists every class by its plain-language name", () => {
    const report = formatReport(makeRecord());

    for (const name of ["Bacterial Blight", "Brown Streak", "Green Mottle", "Mosaic Disease", "Healthy"]) {
      expect(report).toContain(name);
    }
  });

  it("includes what to look for and what to do", () => {
    const report = formatReport(makeRecord());

    expect(report).toContain("Yellow-and-green mosaic patterning across the leaf");
    expect(report).toContain("Do this now:");
    expect(report).toContain("Uproot and destroy the plant");
  });

  it("switches the action heading for a healthy leaf", () => {
    const probabilities = toProbabilities([0.01, 0.01, 0.01, 0.01, 0.96]);
    const report = formatReport(
      makeRecord({ code: "Healthy", confidence: probabilities.Healthy, probabilities }),
    );

    expect(report).toContain("Keep it that way:");
    expect(report).not.toContain("Do this now:");
  });

  it("marks demo output so it cannot be mistaken for a diagnosis", () => {
    expect(formatReport(makeRecord({ demo: true }))).toContain("DEMO");
    expect(formatReport(makeRecord({ demo: false }))).not.toContain("DEMO");
  });
});
