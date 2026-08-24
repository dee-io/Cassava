/**
 * "Recent scans" persistence (Figure 3.6a).
 *
 * Stored on-device with AsyncStorage. Nothing leaves the phone: the system is
 * designed for farmers with poor or no connectivity (Section 1.6).
 */

import AsyncStorage from "@react-native-async-storage/async-storage";

import { MAX_HISTORY_ENTRIES } from "@/config";
import { DISEASES, DISEASE_ORDER, type DiseaseCode } from "@/constants/diseases";
import type { Prediction, ScanRecord } from "@/services/types";

const STORAGE_KEY = "cassavaguard.scans.v1";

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
    isDiseaseCode(record.code)
  );
}

export async function loadHistory(): Promise<ScanRecord[]> {
  try {
    const raw = await AsyncStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isScanRecord);
  } catch (error) {
    console.warn("[CassavaGuard] Could not read scan history:", error);
    return [];
  }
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
    await AsyncStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  } catch (error) {
    // A full disk must not lose the diagnosis the farmer is looking at.
    console.warn("[CassavaGuard] Could not save scan history:", error);
  }
  return record;
}

export async function clearHistory(): Promise<void> {
  await AsyncStorage.removeItem(STORAGE_KEY);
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
