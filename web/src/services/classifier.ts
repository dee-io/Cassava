/**
 * In-browser inference (Objective 4 / Section 3.8).
 *
 * The exported EfficientNetB3 runs inside the page through TensorFlow.js, on
 * WebGL where the device offers it. Nothing is uploaded: the photograph and the
 * diagnosis never leave the phone, which is the point of Section 1.6 — a farmer
 * on a poor connection still gets an answer, and after the first visit the
 * service worker means no connection is needed at all.
 *
 * If no model has been exported to `public/model/` yet, the app falls back to a
 * clearly-labelled demo backend so the interface can still be used. `demo` is
 * surfaced in the UI; a demo result is never presented as a real diagnosis.
 */

import type * as TF from "@tensorflow/tfjs";

import { LABELS_URL, MODEL_URL } from "../config";
import { DISEASE_ORDER, getDisease, type DiseaseCode } from "../constants/diseases";
import { demoClassify } from "./demoClassifier";
import { preprocessImage } from "./preprocess";
import { inspect } from "./quality";
import { argmax, toProbabilities } from "./softmax";
import { INPUT_CHANNELS, INPUT_HEIGHT, INPUT_WIDTH } from "./tensor";
import type { Prediction } from "./types";

/** The subset of a loaded tfjs model this app uses. */
interface LoadedModel {
  predict(input: TF.Tensor): TF.Tensor | TF.Tensor[];
  dispose(): void;
}

interface LabelManifest {
  classes: Array<{ index: number; code: string; label: string }>;
  input: { width: number; height: number; channels: number; normalization: string };
  output: { activation: string; size: number };
}

export type ClassifierStatus = "idle" | "loading" | "ready" | "demo";

/**
 * The label manifest written by the exporter is the contract between the Python
 * and TypeScript halves of the system. If someone edits the taxonomy on one
 * side only, every prediction silently shifts class — so fail loudly at load
 * time instead of quietly misdiagnosing every leaf.
 */
function assertManifestMatchesApp(manifest: LabelManifest): void {
  const modelOrder = manifest.classes.map((entry) => entry.code);
  const appOrder = DISEASE_ORDER as string[];

  if (
    modelOrder.length !== appOrder.length ||
    modelOrder.some((code, index) => code !== appOrder[index])
  ) {
    throw new Error(
      `Class order mismatch. model/labels.json has [${modelOrder.join(", ")}] but ` +
        `src/constants/diseases.ts has [${appOrder.join(", ")}]. Re-export the model ` +
        "or update the taxonomy so the two agree.",
    );
  }

  if (manifest.input.width !== INPUT_WIDTH || manifest.input.height !== INPUT_HEIGHT) {
    throw new Error(
      `Model expects ${manifest.input.width}x${manifest.input.height} input, but the ` +
        `preprocessing pipeline produces ${INPUT_WIDTH}x${INPUT_HEIGHT}. Rebuild the ` +
        "app after re-exporting, so the bundled labels.json is updated too.",
    );
  }

  if (manifest.input.normalization !== "pixel / 255.0") {
    throw new Error(
      `Model was exported with normalization "${manifest.input.normalization}", but ` +
        "the app divides by 255. Update preprocessing to match.",
    );
  }
}

function buildPrediction(
  probabilities: Record<DiseaseCode, number>,
  latencyMs: number,
  demo: boolean,
  hints: Prediction["hints"],
): Prediction {
  const code = argmax(probabilities);
  return {
    code,
    label: getDisease(code).fullName,
    confidence: probabilities[code],
    probabilities,
    latencyMs,
    demo,
    hints,
  };
}

/** Resolve an asset path against the deployed base URL, not the current route. */
function assetUrl(path: string): string {
  return new URL(path, new URL(import.meta.env.BASE_URL, window.location.href)).href;
}

class WebClassifier {
  private tf: typeof TF | null = null;
  private model: LoadedModel | null = null;
  private loading: Promise<void> | null = null;
  private fallbackReason: string | null = null;
  private backendName: string | null = null;

  get status(): ClassifierStatus {
    if (this.model) return "ready";
    if (this.loading) return "loading";
    return this.fallbackReason === null ? "idle" : "demo";
  }

  /** Why the app is in demo mode, or null when a real model is loaded. */
  get reason(): string | null {
    return this.fallbackReason;
  }

  /** Which tfjs backend served the model, for the latency note. */
  get backend(): string | null {
    return this.backendName;
  }

  async load(): Promise<void> {
    if (this.model) return;
    if (this.loading) return this.loading;

    this.loading = (async () => {
      try {
        const manifestResponse = await fetch(assetUrl(LABELS_URL), { cache: "no-cache" });
        if (!manifestResponse.ok) {
          throw new Error(
            `No label manifest at ${LABELS_URL} (HTTP ${manifestResponse.status}).`,
          );
        }
        assertManifestMatchesApp((await manifestResponse.json()) as LabelManifest);

        // Probe before pulling in TensorFlow.js: with no exported model there is
        // no reason to make a demo-mode visitor download a megabyte of runtime.
        const modelUrl = assetUrl(MODEL_URL);
        const probe = await fetch(modelUrl, { cache: "no-cache" });
        if (!probe.ok) {
          throw new Error(
            `No model at ${MODEL_URL} (HTTP ${probe.status}). Export one with ` +
              "`python -m cassavaguard.export_tfjs`.",
          );
        }
        const topology = (await probe.json()) as { format?: string };

        const tf = await import("@tensorflow/tfjs");
        this.tf = tf;
        await tf.ready();
        this.backendName = tf.getBackend();

        // The exporter writes a graph model; `loadLayersModel` stays supported
        // so a model converted with the Keras path also loads.
        this.model = (
          topology.format === "layers-model"
            ? await tf.loadLayersModel(modelUrl)
            : await tf.loadGraphModel(modelUrl)
        ) as unknown as LoadedModel;

        // Warm the shaders so the farmer's first scan is not the slow one, and
        // so the latency this app reports is steady-state, as Section 3.7 asks.
        await this.runModel(new Float32Array(INPUT_WIDTH * INPUT_HEIGHT * INPUT_CHANNELS));
        this.fallbackReason = null;
      } catch (error) {
        this.model?.dispose();
        this.model = null;
        this.fallbackReason =
          error instanceof Error ? error.message : "The model could not be loaded";
        console.warn(`[CassavaGuard] Falling back to demo predictions: ${this.fallbackReason}`);
      }
    })();

    try {
      await this.loading;
    } finally {
      this.loading = null;
    }
  }

  /** Run one tensor through the model and return the raw score vector. */
  private async runModel(tensor: Float32Array): Promise<Float32Array> {
    const tf = this.tf;
    const model = this.model;
    if (!tf || !model) throw new Error("The model is not loaded.");

    const input = tf.tensor4d(tensor, [1, INPUT_HEIGHT, INPUT_WIDTH, INPUT_CHANNELS]);
    let output: TF.Tensor | TF.Tensor[] | null = null;
    try {
      output = model.predict(input);
      const scores = Array.isArray(output) ? output[0]! : output;
      return (await scores.data()) as Float32Array;
    } finally {
      input.dispose();
      if (output) {
        (Array.isArray(output) ? output : [output]).forEach((tensorOut) => tensorOut.dispose());
      }
    }
  }

  async classify(source: Blob | string): Promise<{ prediction: Prediction; previewUri: string }> {
    await this.load();
    const { tensor, previewUri } = await preprocessImage(source);
    const hints = inspect(tensor);

    if (!this.model) {
      const started = performance.now();
      const probabilities = demoClassify(tensor);
      return {
        prediction: buildPrediction(
          probabilities,
          Math.round(performance.now() - started),
          true,
          hints,
        ),
        previewUri,
      };
    }

    const started = performance.now();
    const scores = await this.runModel(tensor);
    const latencyMs = Math.round(performance.now() - started);

    return {
      prediction: buildPrediction(toProbabilities(scores), latencyMs, false, hints),
      previewUri,
    };
  }
}

let instance: WebClassifier | null = null;

export function getClassifier(): WebClassifier {
  instance ??= new WebClassifier();
  return instance;
}

export { buildPrediction };
