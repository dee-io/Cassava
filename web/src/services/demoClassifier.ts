/**
 * Demo backend used only when no trained model has been bundled.
 *
 * This exists so the interface can be built and reviewed before a trained
 * model has been exported. It is NOT a classifier: it derives a stable pseudo-random
 * distribution from the image's own pixels so the same photo always yields the
 * same screen. Every result it produces is flagged `demo: true` and the UI
 * labels it as such - it must never be presented as a diagnosis.
 */

import { DISEASE_ORDER, type DiseaseCode } from "../constants/diseases";

/** Cheap deterministic hash of the input tensor. */
function hashTensor(tensor: Float32Array): number {
  let hash = 2166136261;
  // Sample sparsely: enough pixels to differ between images, few enough to be instant.
  for (let i = 0; i < tensor.length; i += 997) {
    hash ^= Math.round(tensor[i]! * 255);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

function mulberry32(seed: number): () => number {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function demoClassify(tensor: Float32Array): Record<DiseaseCode, number> {
  const random = mulberry32(hashTensor(tensor));

  // One class is boosted so the demo produces a confident-looking winner,
  // matching the shape of a real softmax output.
  const winner = Math.floor(random() * DISEASE_ORDER.length);
  const scores = DISEASE_ORDER.map((_, index) =>
    index === winner ? 3 + random() * 3 : random(),
  );

  const total = scores.reduce((sum, score) => sum + score, 0);
  const probabilities = {} as Record<DiseaseCode, number>;
  DISEASE_ORDER.forEach((code, index) => {
    probabilities[code] = scores[index]! / total;
  });
  return probabilities;
}
