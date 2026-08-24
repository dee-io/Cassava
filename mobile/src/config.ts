/** Build-time switches for the app. */

/** Path of the bundled classifier, relative to the mobile project root. */
export const MODEL_ASSET_PATH = "assets/model/cassava_efficientnetb3.tflite";

/**
 * Confidence below which the result screen warns the farmer rather than
 * presenting a firm diagnosis. Mirrors LOW_CONFIDENCE_THRESHOLD usage.
 */
export const SHOW_ALL_PROBABILITIES = true;

/** Maximum number of past scans kept on the device. */
export const MAX_HISTORY_ENTRIES = 25;

/**
 * Latency target from Section 3.7. The result screen flags any inference that
 * exceeds it so the figure reported in Chapter Four reflects real device data.
 */
export const TARGET_LATENCY_MS = 500;
