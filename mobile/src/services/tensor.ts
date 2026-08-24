/**
 * Pure tensor construction for the model input.
 *
 * Deliberately free of native imports so it can be unit-tested on its own -
 * this is the code that has to agree, byte for byte, with the Python
 * preprocessing in `model/cassavaguard/data.py`.
 */

export const INPUT_WIDTH = 224;
export const INPUT_HEIGHT = 224;
export const INPUT_CHANNELS = 3;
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
