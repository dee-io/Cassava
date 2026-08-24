/**
 * On-device inference (Objective 4 / Section 3.8).
 *
 * The quantised EfficientNetB3 model runs locally through TensorFlow Lite, so a
 * farmer with no mobile data can still get a diagnosis in the field - the
 * motivation given in Section 1.6.
 *
 * If no trained model has been bundled yet, the app falls back to a clearly
 * labelled demo backend so the interface can still be exercised. `demo` is
 * surfaced in the UI; a demo result is never presented as a real diagnosis.
 */

import { Platform } from "react-native";

import { DISEASE_ORDER, getDisease, type DiseaseCode } from "@/constants/diseases";
import { demoClassify } from "@/services/demoClassifier";
import { preprocessImage } from "@/services/preprocess";
import { INPUT_HEIGHT, INPUT_WIDTH } from "@/services/tensor";
import { argmax, toProbabilities } from "@/services/softmax";
import type { Classifier, Prediction } from "@/services/types";

import labels from "../../assets/model/labels.json";

/** Minimal surface of react-native-fast-tflite that this app depends on. */
interface TensorflowModel {
  run(inputs: unknown[]): Promise<unknown[]>;
}

type Delegate = "android-gpu" | "core-ml" | "default";

/**
 * Delegates to try, in order. The hardware-accelerated ones are attempted
 * first and "default" (CPU) always succeeds, so loading degrades rather than
 * fails on a device without GPU support.
 */
const DELEGATES: Delegate[] = Platform.select({
  android: ["android-gpu", "default"],
  ios: ["core-ml", "default"],
  default: ["default"],
});

/**
 * The label manifest written by `export_tflite.py` is the contract between the
 * Python and TypeScript halves of the system. If someone edits the taxonomy on
 * one side only, every prediction would silently shift class - so fail loudly
 * at load time instead.
 */
function assertTaxonomyMatchesModel(): void {
  const modelOrder = labels.classes.map((entry) => entry.code);
  const appOrder = DISEASE_ORDER as string[];

  if (modelOrder.length !== appOrder.length ||
      modelOrder.some((code, index) => code !== appOrder[index])) {
    throw new Error(
      `Class order mismatch. assets/model/labels.json has [${modelOrder.join(", ")}] ` +
        `but src/constants/diseases.ts has [${appOrder.join(", ")}]. ` +
        "Re-export the model or update the taxonomy so the two agree.",
    );
  }

  if (labels.input.width !== INPUT_WIDTH || labels.input.height !== INPUT_HEIGHT) {
    throw new Error(
      `Model expects ${labels.input.width}x${labels.input.height} input, but the ` +
        `preprocessing pipeline produces ${INPUT_WIDTH}x${INPUT_HEIGHT}.`,
    );
  }

  if (labels.input.normalization !== "pixel / 255.0") {
    throw new Error(
      `Model was exported with normalization "${labels.input.normalization}", but ` +
        "the app divides by 255. Update preprocessing to match.",
    );
  }
}

function buildPrediction(
  probabilities: Record<DiseaseCode, number>,
  latencyMs: number,
  demo: boolean,
): Prediction {
  const code = argmax(probabilities);
  return {
    code,
    label: getDisease(code).fullName,
    confidence: probabilities[code],
    probabilities,
    latencyMs,
    demo,
  };
}

class TFLiteClassifier implements Classifier {
  private model: TensorflowModel | null = null;
  private loading: Promise<void> | null = null;
  private fallbackReason: string | null = null;
  private activeDelegate: Delegate | null = null;

  get demo(): boolean {
    return this.model === null && this.loading === null ? this.fallbackReason !== null : false;
  }

  /** Why the app is in demo mode, or null when a real model is loaded. */
  get reason(): string | null {
    return this.fallbackReason;
  }

  /** Which delegate actually served the model, for latency reporting. */
  get delegate(): Delegate | null {
    return this.activeDelegate;
  }

  async load(): Promise<void> {
    if (this.model) return;
    if (this.loading) return this.loading;

    this.loading = (async () => {
      assertTaxonomyMatchesModel();
      try {
        const { loadTensorflowModel } = await import("react-native-fast-tflite");
        // Metro resolves this to the bundled asset; `scripts/ensure-model.js`
        // guarantees the path exists so the bundle always builds.
        const source = require("../../assets/model/cassava_efficientnetb3.tflite");

        // Try the GPU delegate first. A 300 x 300 EfficientNetB3 on the CPU
        // alone is slow against the 500 ms target of Section 3.7, but the
        // delegate is unavailable on some devices, so CPU stays the fallback
        // rather than a hard requirement.
        for (const delegate of DELEGATES) {
          try {
            this.model = (await loadTensorflowModel(
              source,
              delegate,
            )) as unknown as TensorflowModel;
            this.activeDelegate = delegate;
            break;
          } catch (delegateError) {
            console.warn(
              `[CassavaGuard] ${delegate} delegate unavailable: ` +
                (delegateError instanceof Error ? delegateError.message : String(delegateError)),
            );
          }
        }

        if (!this.model) throw new Error("No TensorFlow Lite delegate could load the model.");
        this.fallbackReason = null;
      } catch (error) {
        this.model = null;
        this.fallbackReason =
          error instanceof Error ? error.message : "TensorFlow Lite model unavailable";
        console.warn(
          `[CassavaGuard] Falling back to demo predictions: ${this.fallbackReason}`,
        );
      }
    })();

    try {
      await this.loading;
    } finally {
      this.loading = null;
    }
  }

  async classify(imageUri: string) {
    await this.load();
    const { tensor, previewUri } = await preprocessImage(imageUri);

    if (!this.model) {
      const started = Date.now();
      const probabilities = demoClassify(tensor);
      return {
        prediction: buildPrediction(probabilities, Date.now() - started, true),
        previewUri,
      };
    }

    const started = Date.now();
    const outputs = await this.model.run([tensor]);
    const latencyMs = Date.now() - started;

    const raw = outputs[0];
    if (!raw || typeof (raw as ArrayLike<number>).length !== "number") {
      throw new Error("TensorFlow Lite returned no output tensor.");
    }

    const probabilities = toProbabilities(raw as ArrayLike<number>);
    return { prediction: buildPrediction(probabilities, latencyMs, false), previewUri };
  }
}

let instance: TFLiteClassifier | null = null;

export function getClassifier(): TFLiteClassifier {
  instance ??= new TFLiteClassifier();
  return instance;
}

export { buildPrediction };
