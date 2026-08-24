/**
 * "Recent scans" persistence (Figure 3.6a).
 *
 * Nothing leaves the browser: the system is designed for farmers with poor or
 * no connectivity (Section 1.6), so the record of what was scanned lives on the
 * device that scanned it.
 */

import { MAX_HISTORY_ENTRIES } from "../config";
import { DISEASES, DISEASE_ORDER, type DiseaseCode } from "../constants/diseases";
import { defaultStore, type KeyValueStore } from "./storage";
import type { Prediction, ScanRecord } from "./types";

const STORAGE_KEY = "cassavaguard.scans.v1";

let store: KeyValueStore = defaultStore();

/** Swap the backing store — used by the tests. */
export function useStore(replacement: KeyValueStore): void {
  store = replacement;
}

function isDiseaseCode(value: unknown): value is DiseaseCode {
  return typeof value === "string" && (DISEASE_ORDER as string[]).includes(value);
}

/** Guard against corrupt or schema-drifted entries rather than crashing at render. */
function isScanRecord(value: unknown): value is ScanRecord {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Partial<ScanRecord>;
  return (
    typeof record.id === "string" &&
    typeof record.imageUri === "string" &&
    typeof record.scannedAt === "string" &&
    typeof record.confidence === "number" &&
    typeof record.probabilities === "object" &&
    record.probabilities !== null &&
    isDiseaseCode(record.code)
  );
}

export async function loadHistory(): Promise<ScanRecord[]> {
  try {
    const parsed = await store.get<unknown>(STORAGE_KEY);
    if (!Array.isArray(parsed)) return [];
    // Records written before hints existed are still perfectly good scans.
    return parsed.filter(isScanRecord).map((record) => ({ ...record, hints: record.hints ?? [] }));
  } catch (error) {
    console.warn("[CassavaGuard] Could not read scan history:", error);
    return [];
  }
}

export async function findScan(id: string): Promise<ScanRecord | null> {
  const history = await loadHistory();
  return history.find((record) => record.id === id) ?? null;
}

export async function addScan(
  prediction: Prediction,
  imageUri: string,
): Promise<ScanRecord> {
  const record: ScanRecord = {
    ...prediction,
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    imageUri,
    scannedAt: new Date().toISOString(),
  };

  const existing = await loadHistory();
  const next = [record, ...existing].slice(0, MAX_HISTORY_ENTRIES);
  try {
    await store.set(STORAGE_KEY, next);
  } catch (error) {
    // A full disk must not lose the diagnosis the farmer is looking at: the
    // record is still returned, it just is not in tomorrow's history.
    console.warn("[CassavaGuard] Could not save scan history:", error);
  }
  return record;
}

export async function clearHistory(): Promise<void> {
  await store.remove(STORAGE_KEY);
}

export interface HistorySummary {
  total: number;
  healthy: number;
  diseased: number;
}

/** Counts for the header of the history tab. */
export function summarise(records: ScanRecord[]): HistorySummary {
  let healthy = 0;
  for (const record of records) {
    if (DISEASES[record.code].healthy) healthy += 1;
  }
  return { total: records.length, healthy, diseased: records.length - healthy };
}
