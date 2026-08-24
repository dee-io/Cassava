/** Build-time switches for the web client. */

/**
 * Where the TensorFlow.js model lives, relative to the site root. Written by
 * `python -m cassavaguard.export_tfjs`. If the file is not there, the app runs
 * in clearly-labelled demo mode rather than failing.
 */
export const MODEL_URL = "model/model.json";

/** The label manifest, written next to the model by the same command. */
export const LABELS_URL = "model/labels.json";

/**
 * Confidence below which the result is presented as a hint rather than a
 * diagnosis. The banner on the diagnosis screen quotes this number, so
 * changing it here changes the copy too.
 *
 * Note: `mobile/src/constants/diseases.ts` currently uses 0.6. The two clients
 * should agree before the figures in Chapter Four are quoted from either one.
 */
export const LOW_CONFIDENCE_THRESHOLD = 0.55;

/** Maximum number of past scans kept in the browser. */
export const MAX_HISTORY_ENTRIES = 25;

/**
 * Latency target from Section 3.7. The diagnosis screen flags any inference
 * that exceeds it, so the reported figure reflects real device data.
 */
export const TARGET_LATENCY_MS = 500;

/** JPEG quality used for the stored preview of each scan. */
export const PREVIEW_QUALITY = 0.85;
