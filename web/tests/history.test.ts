import { beforeEach, describe, expect, it } from "vitest";

import { MAX_HISTORY_ENTRIES } from "../src/config";
import type { DiseaseCode } from "../src/constants/diseases";
import {
  addScan,
  clearHistory,
  findScan,
  loadHistory,
  summarise,
  useStore,
} from "../src/services/history";
import { memoryStore, type KeyValueStore } from "../src/services/storage";
import type { Prediction, ScanRecord } from "../src/services/types";

function prediction(code: DiseaseCode, confidence = 0.9): Prediction {
  const probabilities = { CBB: 0, CBSD: 0, CGM: 0, CMD: 0, Healthy: 0 } as Record<
    DiseaseCode,
    number
  >;
  probabilities[code] = confidence;
  return {
    code,
    label: code,
    confidence,
    probabilities,
    latencyMs: 120,
    demo: false,
    hints: [],
  };
}

let store: KeyValueStore;

beforeEach(() => {
  store = memoryStore();
  useStore(store);
});

describe("addScan", () => {
  it("returns a record carrying the prediction, the image and a timestamp", async () => {
    const record = await addScan(prediction("CMD"), "data:image/jpeg;base64,AAA");
    expect(record.code).toBe("CMD");
    expect(record.imageUri).toBe("data:image/jpeg;base64,AAA");
    expect(Number.isNaN(Date.parse(record.scannedAt))).toBe(false);
    expect(record.id).not.toHaveLength(0);
  });

  it("puts the newest scan first", async () => {
    await addScan(prediction("CBB"), "a");
    await addScan(prediction("Healthy"), "b");
    expect((await loadHistory()).map((record) => record.code)).toEqual(["Healthy", "CBB"]);
  });

  it("keeps only the most recent entries", async () => {
    for (let i = 0; i < MAX_HISTORY_ENTRIES + 5; i += 1) {
      await addScan(prediction("CGM"), `image-${i}`);
    }
    const history = await loadHistory();
    expect(history).toHaveLength(MAX_HISTORY_ENTRIES);
    expect(history[0]!.imageUri).toBe(`image-${MAX_HISTORY_ENTRIES + 4}`);
  });

  it("still returns the record when storage refuses to write", async () => {
    useStore({
      ...memoryStore(),
      set: () => Promise.reject(new Error("QuotaExceededError")),
    });
    await expect(addScan(prediction("CBSD"), "a")).resolves.toMatchObject({ code: "CBSD" });
  });
});

describe("loadHistory", () => {
  it("is empty before anything is scanned", async () => {
    expect(await loadHistory()).toEqual([]);
  });

  it("drops corrupt entries instead of crashing the history tab", async () => {
    const good = await addScan(prediction("CMD"), "a");
    await store.set("cassavaguard.scans.v1", [
      good,
      { id: "no-code", imageUri: "b", scannedAt: "now", confidence: 0.5 },
      null,
      "nonsense",
    ]);
    expect(await loadHistory()).toHaveLength(1);
  });

  it("reads records written before quality hints existed", async () => {
    const record = await addScan(prediction("CBB"), "a");
    const { hints, ...legacy } = record as ScanRecord & { hints?: unknown };
    void hints;
    await store.set("cassavaguard.scans.v1", [legacy]);
    expect((await loadHistory())[0]!.hints).toEqual([]);
  });
});

describe("findScan", () => {
  it("finds a scan by id, and returns null for one that has been cleared", async () => {
    const record = await addScan(prediction("CGM"), "a");
    expect((await findScan(record.id))?.id).toBe(record.id);
    await clearHistory();
    expect(await findScan(record.id)).toBeNull();
  });
});

describe("summarise", () => {
  it("counts healthy against diseased", async () => {
    await addScan(prediction("Healthy"), "a");
    await addScan(prediction("CMD"), "b");
    await addScan(prediction("CBB"), "c");
    expect(summarise(await loadHistory())).toEqual({ total: 3, healthy: 1, diseased: 2 });
  });

  it("counts nothing when nothing has been scanned", () => {
    expect(summarise([])).toEqual({ total: 0, healthy: 0, diseased: 0 });
  });
});
