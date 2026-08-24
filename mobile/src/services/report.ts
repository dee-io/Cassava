/** Plain-text scan report for the "Share / Save Report" action (Figure 3.6c). */

import { getDisease } from "@/constants/diseases";
import { ranked } from "@/services/softmax";
import type { ScanRecord } from "@/services/types";

export function formatReport(record: ScanRecord): string {
  const disease = getDisease(record.code);
  const when = new Date(record.scannedAt).toLocaleString();

  const distribution = ranked(record.probabilities)
    .map((entry) => `  ${entry.code.padEnd(8)} ${(entry.probability * 100).toFixed(1)}%`)
    .join("\n");

  return [
    "CassavaGuard - Leaf Disease Report",
    "==================================",
    `Date            : ${when}`,
    `Diagnosis       : ${disease.label}${disease.healthy ? "" : ` (${record.code})`}`,
    `Confidence      : ${(record.confidence * 100).toFixed(1)}%`,
    `Inference time  : ${record.latencyMs} ms`,
    record.demo ? "MODE            : DEMO - not a real diagnosis" : "",
    "",
    "Full class probabilities:",
    distribution,
    "",
    "Symptoms associated with this class:",
    ...disease.symptoms.map((symptom) => `  - ${symptom}`),
    "",
    "Recommended action:",
    ...disease.treatment.map((step) => `  - ${step}`),
    "",
    "Generated on-device by CassavaGuard (MobileNetV2 + EfficientNetB0 hybrid model).",
    "This is a decision-support tool; confirm serious outbreaks with an agricultural",
    "extension officer.",
  ]
    .filter((line) => line !== "")
    .join("\n");
}
