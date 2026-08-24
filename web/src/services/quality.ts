/**
 * Photograph quality checks.
 *
 * A classifier will happily return a confident-looking softmax for a blurred,
 * dark or leafless photo, and the farmer has no way to tell that the number is
 * meaningless. These checks look at the same 300 x 300 tensor the model is
 * about to see and say, in plain language, what is wrong with the picture —
 * so an unusable result is explained rather than merely low.
 *
 * They are deliberately cheap (three passes over 90,000 pixels, no allocation
 * beyond one luminance plane) and free of DOM imports, so they run in the same
 * tick as preprocessing and can be unit-tested without a browser.
 */

import { INPUT_CHANNELS, INPUT_HEIGHT, INPUT_WIDTH } from "./tensor";

export type QualityCode = "focus" | "dark" | "bright" | "coverage";

export interface QualityHint {
  code: QualityCode;
  /** Sentence shown in the banner on the diagnosis screen. */
  message: string;
  /** Blue for advice, amber when the reading is likely to be wrong. */
  tone: "info" | "warn";
}

export interface QualityMetrics {
  /** Variance of the Laplacian over luminance (0-255 scale). Higher is sharper. */
  focus: number;
  /** Mean luminance, 0-255. */
  brightness: number;
  /** Fraction of the frame that looks like foliage, 0-1. */
  foliage: number;
}

/**
 * Sharpness below this reads as out of focus. The variance-of-Laplacian rule
 * of thumb is ~100 on a full-resolution photograph; the threshold is lower
 * here because the tensor has already been downscaled to 300 x 300, which
 * flattens fine texture. Set conservatively: a false "out of focus" on a good
 * photo is worse than staying quiet on a marginal one.
 */
const FOCUS_FLOOR = 45;
const DARK_FLOOR = 50;
const BRIGHT_CEILING = 205;
const FOLIAGE_FLOOR = 0.25;

/** Rec. 601 luminance, on the 0-255 scale the thresholds above are written in. */
function luminancePlane(tensor: Float32Array): Float32Array {
  const pixels = INPUT_WIDTH * INPUT_HEIGHT;
  const luma = new Float32Array(pixels);
  for (let pixel = 0; pixel < pixels; pixel += 1) {
    const at = pixel * INPUT_CHANNELS;
    luma[pixel] =
      (0.299 * tensor[at]! + 0.587 * tensor[at + 1]! + 0.114 * tensor[at + 2]!) * 255;
  }
  return luma;
}

export function measure(tensor: Float32Array): QualityMetrics {
  const expected = INPUT_WIDTH * INPUT_HEIGHT * INPUT_CHANNELS;
  if (tensor.length !== expected) {
    throw new Error(`Expected a ${expected}-value tensor, received ${tensor.length}.`);
  }

  const luma = luminancePlane(tensor);

  let sum = 0;
  for (let i = 0; i < luma.length; i += 1) sum += luma[i]!;
  const brightness = sum / luma.length;

  // Variance of the 4-neighbour Laplacian across the interior of the frame.
  let laplacianSum = 0;
  let laplacianSquares = 0;
  let count = 0;
  for (let y = 1; y < INPUT_HEIGHT - 1; y += 1) {
    const row = y * INPUT_WIDTH;
    for (let x = 1; x < INPUT_WIDTH - 1; x += 1) {
      const at = row + x;
      const value =
        4 * luma[at]! -
        luma[at - 1]! -
        luma[at + 1]! -
        luma[at - INPUT_WIDTH]! -
        luma[at + INPUT_WIDTH]!;
      laplacianSum += value;
      laplacianSquares += value * value;
      count += 1;
    }
  }
  const mean = laplacianSum / count;
  const focus = laplacianSquares / count - mean * mean;

  // Foliage: green at least holds its own against red and clearly beats blue.
  // That admits the yellow-green of mosaic disease and the chlorosis of brown
  // streak, while excluding sky, skin, and bare soil.
  let foliagePixels = 0;
  for (let pixel = 0; pixel < INPUT_WIDTH * INPUT_HEIGHT; pixel += 1) {
    const at = pixel * INPUT_CHANNELS;
    const r = tensor[at]! * 255;
    const g = tensor[at + 1]! * 255;
    const b = tensor[at + 2]! * 255;
    if (g > b + 8 && g >= 0.95 * r) foliagePixels += 1;
  }
  const foliage = foliagePixels / (INPUT_WIDTH * INPUT_HEIGHT);

  return { focus, brightness, foliage };
}

/**
 * Turn the measurements into advice, most serious first. At most two hints are
 * returned: a wall of warnings reads as noise and gets dismissed.
 */
export function inspect(tensor: Float32Array): QualityHint[] {
  const { focus, brightness, foliage } = measure(tensor);
  const hints: QualityHint[] = [];

  if (focus < FOCUS_FLOOR) {
    hints.push({
      code: "focus",
      tone: "info",
      message:
        "The photo is out of focus. Hold the phone steady, tap the leaf to focus, " +
        "and keep about 20–30 cm away.",
    });
  }

  if (brightness < DARK_FLOOR) {
    hints.push({
      code: "dark",
      tone: "info",
      message:
        "The photo is too dark to read reliably. Take it outdoors in daylight rather " +
        "than in shade or indoors.",
    });
  } else if (brightness > BRIGHT_CEILING) {
    hints.push({
      code: "bright",
      tone: "info",
      message:
        "The photo is washed out by glare. Keep the sun behind you and avoid direct " +
        "midday light on the leaf.",
    });
  }

  if (foliage < FOLIAGE_FLOOR) {
    hints.push({
      code: "coverage",
      tone: "warn",
      message:
        "Not much leaf is in frame. Fill the picture with a single leaf held flat " +
        "against a plain background such as soil or your hand.",
    });
  }

  // Coverage is the one that invalidates the reading outright, so it leads.
  hints.sort((a, b) => (a.tone === b.tone ? 0 : a.tone === "warn" ? -1 : 1));
  return hints.slice(0, 2);
}
