/** Plain-text scan report for the share action on the diagnosis screen. */

import { getDisease } from "@/constants/diseases";
import { DISEASES } from "@/constants/diseases";
import { ranked } from "@/services/softmax";
import type { ScanRecord } from "@/services/types";

export function formatReport(record: ScanRecord): string {
  const disease = getDisease(record.code);
  const when = new Date(record.scannedAt).toLocaleString();

  const distribution = ranked(record.probabilities)
    .map((entry) => `  ${DISEASES[entry.code].name.padEnd(18)} ${(entry.probability * 100).toFixed(1)}%`)
    .join("\n");

  return [
    "CassavaGuard — Leaf Diagnosis",
    "=============================",
    `Date        : ${when}`,
    `Diagnosis   : ${disease.fullName}`,
    `Confidence  : ${(record.confidence * 100).toFixed(1)}%`,
    `Analysed in : ${record.latencyMs} ms`,
    record.demo ? "MODE        : DEMO — not a real diagnosis" : "",
    "",
    "All classes:",
    distribution,
    "",
    "What to look for:",
    ...disease.symptoms.map((symptom) => `  - ${symptom}`),
    "",
    disease.healthy ? "Keep it that way:" : "Do this now:",
    ...disease.actions.map((action) => `  - ${action}`),
    "",
    "Analysed on-device by CassavaGuard (modified EfficientNetB3).",
    "This is a decision-support tool; confirm serious outbreaks with an",
    "agricultural extension officer.",
  ]
    .filter((line) => line !== "")
    .join("\n");
}
