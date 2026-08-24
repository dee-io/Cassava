#!/usr/bin/env node
/**
 * Guarantee that `assets/model/cassava_efficientnetb3.tflite` exists before Metro runs.
 *
 * Metro resolves `require()` at bundle time, so a missing model file breaks the
 * build outright rather than failing gracefully. Trained models are large
 * binaries and are deliberately not committed, so this creates a placeholder
 * when none is present. `classifier.ts` detects that the placeholder is not a
 * loadable model and drops into the clearly-labelled demo mode.
 */

const fs = require("node:fs");
const path = require("node:path");

const MODEL_PATH = path.join(__dirname, "..", "assets", "model", "cassava_efficientnetb3.tflite");
const PLACEHOLDER_NOTE = Buffer.from(
  "CASSAVAGUARD_PLACEHOLDER\n" +
    "This is not a TensorFlow Lite model. Train the hybrid model and run:\n" +
    "  python -m cassavaguard.export_tflite --model artifacts/cassava_efficientnetb3.keras\n",
  "utf8",
);

function main() {
  if (fs.existsSync(MODEL_PATH)) {
    const size = fs.statSync(MODEL_PATH).size;
    if (size > PLACEHOLDER_NOTE.length) {
      console.log(`[CassavaGuard] Using bundled model (${(size / 1e6).toFixed(1)} MB).`);
      return;
    }
    console.warn("[CassavaGuard] Placeholder model present — the app will run in DEMO MODE.");
    return;
  }

  fs.mkdirSync(path.dirname(MODEL_PATH), { recursive: true });
  fs.writeFileSync(MODEL_PATH, PLACEHOLDER_NOTE);
  console.warn(
    "[CassavaGuard] No trained model found; wrote a placeholder.\n" +
      "               The app will run in DEMO MODE until you export a real model.",
  );
}

main();
