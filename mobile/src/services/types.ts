import type { DiseaseCode } from "@/constants/diseases";

export interface Prediction {
  /** Winning class. */
  code: DiseaseCode;
  /** Full disease name, captured at scan time. */
  label: string;
  /** Softmax probability of the winning class, in [0, 1]. */
  confidence: number;
  /** Full softmax distribution, keyed by class code. */
  probabilities: Record<DiseaseCode, number>;
  /** End-to-end time from tensor ready to softmax out, in milliseconds. */
  latencyMs: number;
  /** True when the prediction came from the demo backend, not a trained model. */
  demo: boolean;
}

export interface ScanRecord extends Prediction {
  id: string;
  imageUri: string;
  /** ISO 8601 timestamp. */
  scannedAt: string;
}

export interface Classifier {
  readonly demo: boolean;
  load(): Promise<void>;
  classify(imageUri: string): Promise<{ prediction: Prediction; previewUri: string }>;
}
