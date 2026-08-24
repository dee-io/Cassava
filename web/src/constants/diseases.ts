/**
 * The five conditions the model classifies, with the field guidance shown
 * around each one.
 *
 * `code` is the contract with the model: its order MUST match `CLASS_NAMES` in
 * `model/cassavaguard/config.py`, because the softmax output is positional.
 * `public/model/labels.json`, written by the TensorFlow.js exporter, is the
 * authoritative copy of that order and is checked against this table at load
 * time by `classifier.ts` and at build time by `tests/labels.test.ts`.
 *
 * This table is kept identical to `mobile/src/constants/diseases.ts`: the two
 * clients diagnose the same plant from the same weights, so they must give the
 * same advice. `tests/labels.test.ts` pins the class order; the prose below is
 * the copy shown to a farmer standing in a field, and the codes are kept out of
 * the interface — someone diagnosing a plant needs to read "Bacterial Blight",
 * not "CBB".
 */

export type DiseaseCode = "CBB" | "CBSD" | "CGM" | "CMD" | "Healthy";

/** How quickly the farmer needs to act. Drives the badge on the guide. */
export type Urgency = "act-now" | "act-soon" | "monitor" | "none";

export interface DiseaseInfo {
  code: DiseaseCode;
  /** Short name used in results and history. */
  name: string;
  /** Full name used as a guide heading. */
  fullName: string;
  healthy: boolean;
  urgency: Urgency;
  /** One-paragraph description for the guide. */
  summary: string;
  /** What to look for on the leaf. */
  symptoms: string[];
  /** Concrete steps, ordered by what matters most. */
  actions: string[];
  /** Thumbnail tint used when a scan has no image. */
  swatch: string;
}

export const URGENCY_LABEL: Record<Urgency, string> = {
  "act-now": "Act now",
  "act-soon": "Act soon",
  monitor: "Monitor closely",
  none: "No action needed",
};

export const DISEASE_ORDER: DiseaseCode[] = ["CBB", "CBSD", "CGM", "CMD", "Healthy"];

export const DISEASES: Record<DiseaseCode, DiseaseInfo> = {
  CBB: {
    code: "CBB",
    name: "Bacterial Blight",
    fullName: "Cassava Bacterial Blight",
    healthy: false,
    urgency: "act-soon",
    summary:
      "A bacterial disease that starts as water-soaked angular leaf spots and can " +
      "progress to wilting, stem cankers and shoot dieback. It spreads fastest in wet " +
      "weather and travels on tools and infected cuttings.",
    symptoms: [
      "Angular water-soaked spots between the leaf veins",
      "Spots joining into brown blight, then wilting",
      "Gum oozing from stems and leaf stalks",
    ],
    actions: [
      "Do not take cuttings from this plant or any plant near it",
      "Avoid moving through the field while the leaves are wet",
      "Disinfect cutlasses and pruning tools before using them elsewhere",
      "Uproot and burn badly affected plants — do not compost them",
      "Plant a non-host crop such as maize here next season",
    ],
    swatch: "#B8A44E",
  },
  CBSD: {
    code: "CBSD",
    name: "Brown Streak",
    fullName: "Cassava Brown Streak",
    healthy: false,
    urgency: "act-now",
    summary:
      "Leaf symptoms stay mild while the roots develop a dry brown necrosis that makes " +
      "them unsellable. Because the damage is hidden underground, a mild-looking plant " +
      "can still lose its entire harvest.",
    symptoms: [
      "Yellow blotches or chlorosis along the leaf veins",
      "Brown streaks on green stems",
      "Dry brown rot inside the roots when cut open",
    ],
    actions: [
      "Cut open a root from an affected plant to check for brown rot",
      "Harvest early if the roots are still usable — the rot spreads with time",
      "Uproot and destroy affected plants once you have checked them",
      "Control whitefly, which carries the virus between plants",
      "Take next season's cuttings from a clean field, not this one",
    ],
    swatch: "#8C7A3F",
  },
  CGM: {
    code: "CGM",
    name: "Green Mottle",
    fullName: "Cassava Green Mottle",
    healthy: false,
    urgency: "monitor",
    summary:
      "Green mottling and puckering of the young leaves. Plants frequently recover as " +
      "they mature, so this is usually a matter for watching rather than uprooting.",
    symptoms: [
      "Green-on-green mottling on young leaves",
      "Puckered, crinkled or distorted leaf edges",
      "Shoot tips stunted while older leaves look normal",
    ],
    actions: [
      "Mark the plant and re-scan it in two to three weeks",
      "Keep the plant vigorous with adequate water and weeding",
      "Do not take cuttings from it until the new growth is clean",
      "Uproot only if the shoot tips stay stunted as the plant matures",
    ],
    swatch: "#6FA046",
  },
  CMD: {
    code: "CMD",
    name: "Mosaic Disease",
    fullName: "Cassava Mosaic Disease",
    healthy: false,
    urgency: "act-now",
    summary:
      "The most widespread cassava disease in Africa. Whiteflies and infected cuttings " +
      "spread it, and infected plants produce far smaller roots for the rest of their " +
      "life — there is no recovery once a plant is infected.",
    symptoms: [
      "Yellow-and-green mosaic patterning across the leaf",
      "Leaves twisted, curled or misshapen",
      "Smaller leaves and stunted overall growth",
    ],
    actions: [
      "Uproot and destroy the plant — it will not recover",
      "Check neighbouring plants for the same mosaic pattern",
      "Control whitefly, which carries the virus between plants",
      "Use a resistant variety and certified cuttings next season",
      "Inspect new plantings weekly for the first three months",
    ],
    swatch: "#C9C24A",
  },
  Healthy: {
    code: "Healthy",
    name: "Healthy",
    fullName: "Healthy leaf",
    healthy: true,
    urgency: "none",
    summary:
      "No disease pattern detected in this leaf. Keep scouting — the diseases above " +
      "spread from neighbouring plants and from whitefly, so a clean plant today can " +
      "be infected next month.",
    symptoms: [
      "Even green colour across the whole leaf",
      "No mottling, streaking or water-soaked spots",
      "Normal leaf shape and size for the plant's age",
    ],
    actions: [
      "Keep checking the field weekly, especially for whitefly",
      "Keep the plot weeded and free of crop debris",
      "Take next season's cuttings from plants like this one",
      "Re-scan any plant that starts to change colour",
    ],
    swatch: "#3E8E53",
  },
};

/** Shown on the scan screen — the difference between a usable photo and a guess. */
export const CAPTURE_TIPS: string[] = [
  "Fill the frame with one leaf, held flat",
  "Use daylight and keep the sun behind you",
  "Use a plain background such as soil or your hand",
  "Photograph young leaves — symptoms show there first",
];

export function getDisease(code: DiseaseCode): DiseaseInfo {
  return DISEASES[code];
}
