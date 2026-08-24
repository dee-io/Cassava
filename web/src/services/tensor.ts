/**
 * Pure tensor construction for the model input.
 *
 * Deliberately free of DOM and TensorFlow imports so it can be unit-tested on
 * its own — this is the code that has to agree, value for value, with the
 * Python preprocessing in `model/cassavaguard/data.py` and with
 * `mobile/src/services/tensor.ts`.
 *
 * The input geometry is read from `labels.json`, which the exporter writes from
 * the same `DataConfig` the model was trained with. Hard-coding it here would
 * mean a resolution change had to be remembered in three languages; reading it
 * means re-exporting the model is enough.
 */

import labels from "../../public/model/labels.json";

export const INPUT_WIDTH = labels.input.width;
export const INPUT_HEIGHT = labels.input.height;
export const INPUT_CHANNELS = labels.input.channels;
export const INPUT_SIZE = INPUT_WIDTH * INPUT_HEIGHT * INPUT_CHANNELS;

/**
 * Convert decoded RGBA bytes to the NHWC float tensor the model expects.
 *
 * The alpha channel is dropped (the model is trained on RGB) and each channel
 * is divided by 255.0, exactly as in Section 3.3.2.
 */
export function rgbaToTensor(rgba: Uint8Array | Uint8ClampedArray): Float32Array {
  const pixelCount = INPUT_WIDTH * INPUT_HEIGHT;
  if (rgba.length < pixelCount * 4) {
    throw new Error(
      `Expected at least ${pixelCount * 4} RGBA bytes, received ${rgba.length}.`,
    );
  }

  const tensor = new Float32Array(INPUT_SIZE);
  for (let pixel = 0; pixel < pixelCount; pixel += 1) {
    const source = pixel * 4;
    const target = pixel * INPUT_CHANNELS;
    tensor[target] = rgba[source]! / 255.0;
    tensor[target + 1] = rgba[source + 1]! / 255.0;
    tensor[target + 2] = rgba[source + 2]! / 255.0;
  }
  return tensor;
}
