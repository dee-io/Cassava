import { DISEASE_ORDER, type DiseaseCode } from "../constants/diseases";

/**
 * Map a raw model output vector onto the disease taxonomy.
 *
 * The model's final layer is already softmax (Section 3.5.1), but TFLite
 * quantisation can leave the values fractionally off unity, so they are
 * renormalised before being reported as confidences.
 */
export function toProbabilities(output: ArrayLike<number>): Record<DiseaseCode, number> {
  if (output.length !== DISEASE_ORDER.length) {
    throw new Error(
      `Model returned ${output.length} scores but the taxonomy has ` +
        `${DISEASE_ORDER.length} classes. The bundled model and ` +
        "src/constants/diseases.ts are out of sync.",
    );
  }

  let total = 0;
  for (let i = 0; i < output.length; i += 1) {
    const value = output[i]!;
    if (!Number.isFinite(value) || value < 0) {
      throw new Error(`Model returned an invalid score at index ${i}: ${value}`);
    }
    total += value;
  }
  if (total <= 0) {
    throw new Error("Model returned an all-zero score vector.");
  }

  const probabilities = {} as Record<DiseaseCode, number>;
  DISEASE_ORDER.forEach((code, index) => {
    probabilities[code] = output[index]! / total;
  });
  return probabilities;
}

/** Class code with the highest probability. */
export function argmax(probabilities: Record<DiseaseCode, number>): DiseaseCode {
  let best = DISEASE_ORDER[0]!;
  for (const code of DISEASE_ORDER) {
    if (probabilities[code] > probabilities[best]) {
      best = code;
    }
  }
  return best;
}

/** Classes ordered from most to least likely. */
export function ranked(
  probabilities: Record<DiseaseCode, number>,
): Array<{ code: DiseaseCode; probability: number }> {
  return DISEASE_ORDER.map((code) => ({ code, probability: probabilities[code] })).sort(
    (a, b) => b.probability - a.probability,
  );
}
