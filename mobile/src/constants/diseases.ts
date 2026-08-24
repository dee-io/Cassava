/**
 * Disease taxonomy, symptoms and field guidance.
 *
 * The `code` order MUST match `CLASS_NAMES` in `model/cassavaguard/config.py`,
 * because the model's softmax output is positional. `assets/model/labels.json`,
 * written by the TFLite exporter, is the authoritative copy of that order and
 * is checked against this table at runtime by `classifier.ts`.
 */

export type DiseaseCode = "CBB" | "CBSD" | "CGM" | "CMD" | "Healthy";

export interface DiseaseInfo {
  code: DiseaseCode;
  /** Full name as used in the dissertation. */
  label: string;
  /** Cause, as given in Section 1.7 (Definition of Terms). */
  cause: string;
  healthy: boolean;
  /** Observable leaf symptoms, shown on the result screen. */
  symptoms: string[];
  /** Practical steps a smallholder farmer can take. */
  treatment: string[];
}

export const DISEASE_ORDER: DiseaseCode[] = ["CBB", "CBSD", "CGM", "CMD", "Healthy"];

export const DISEASES: Record<DiseaseCode, DiseaseInfo> = {
  CBB: {
    code: "CBB",
    label: "Cassava Bacterial Blight",
    cause: "Bacterial infection by Xanthomonas axonopodis pv. manihotis.",
    healthy: false,
    symptoms: [
      "Angular water-soaked leaf spots",
      "Leaf blight, wilting and die-back",
      "Gum exudate on stems and petioles",
    ],
    treatment: [
      "Remove and burn infected plants; do not compost them.",
      "Take cuttings only from healthy, disease-free stems.",
      "Rotate cassava with a non-host crop such as maize for one season.",
      "Disinfect cutting tools between plants to avoid spreading the bacterium.",
      "Avoid working in the field while the foliage is wet.",
    ],
  },
  CBSD: {
    code: "CBSD",
    label: "Cassava Brown Streak Disease",
    cause: "Viral infection spread by whiteflies and infected planting material.",
    healthy: false,
    symptoms: [
      "Yellow blotches or chlorosis along leaf veins",
      "Brown streaks on green stems",
      "Dry brown necrotic rot inside the tuberous roots",
    ],
    treatment: [
      "Uproot and destroy affected plants to stop the virus spreading.",
      "Plant certified CBSD-tolerant varieties where they are available.",
      "Control whitefly populations, which transmit the virus.",
      "Harvest early if infection is detected late, to limit root necrosis.",
      "Never take cuttings from a symptomatic plant.",
    ],
  },
  CGM: {
    code: "CGM",
    label: "Cassava Green Mite Damage",
    cause: "Pest infestation by the green mite Mononychellus tanajoa.",
    healthy: false,
    symptoms: [
      "Yellow speckling and chlorosis on young leaves",
      "Leaf distortion and reduced leaf size",
      "Stunted shoot tips in severe infestations",
    ],
    treatment: [
      "Encourage predatory mites, the recommended biological control.",
      "Plant early in the season to avoid peak dry-season mite pressure.",
      "Keep plants vigorous with adequate soil moisture and nutrition.",
      "Remove and destroy heavily infested shoot tips.",
      "Use acaricide only on severe outbreaks, following label instructions.",
    ],
  },
  CMD: {
    code: "CMD",
    label: "Cassava Mosaic Disease",
    cause: "Viral infection transmitted by whiteflies and infected cuttings.",
    healthy: false,
    symptoms: [
      "Mosaic or mottled yellow-and-green leaf patterns",
      "Leaf deformation and curling",
      "Reduced leaf size and stunted growth",
    ],
    treatment: [
      "Remove infected plants promptly (roguing) to reduce the virus reservoir.",
      "Use CMD-resistant varieties for the next planting cycle.",
      "Source cuttings only from certified disease-free stems.",
      "Control whiteflies, the insect vector of the virus.",
      "Inspect fields regularly during the first three months after planting.",
    ],
  },
  Healthy: {
    code: "Healthy",
    label: "Healthy",
    cause: "No disease symptoms detected in this leaf image.",
    healthy: true,
    symptoms: [
      "Uniform green colouration",
      "No mosaic, streaking or necrotic lesions",
      "Normal leaf shape and size",
    ],
    treatment: [
      "Continue routine field monitoring, especially for whiteflies.",
      "Maintain good field hygiene and remove weeds.",
      "Keep using certified planting material for the next cycle.",
      "Re-scan any plant that begins to show discolouration.",
    ],
  },
};

/** Below this confidence the result is shown as uncertain rather than a diagnosis. */
export const LOW_CONFIDENCE_THRESHOLD = 0.6;

export function getDisease(code: DiseaseCode): DiseaseInfo {
  return DISEASES[code];
}
