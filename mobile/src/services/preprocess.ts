/**
 * Image preprocessing, mirroring Sections 3.3.1 and 3.3.2 of the methodology.
 *
 * A photo taken on a phone is a multi-megapixel JPEG; the model wants a
 * 224 x 224 x 3 float tensor in [0, 1]. The resize is delegated to the native
 * image pipeline (fast, hardware-backed) and only the final 224 x 224 JPEG is
 * decoded to pixels in JavaScript, which keeps the JS work to ~150 KB.
 */

import { toByteArray } from "base64-js";
import * as ImageManipulator from "expo-image-manipulator";
import { decode as decodeJpeg } from "jpeg-js";

import { INPUT_HEIGHT, INPUT_WIDTH, rgbaToTensor } from "@/services/tensor";

export { INPUT_CHANNELS, INPUT_HEIGHT, INPUT_SIZE, INPUT_WIDTH, rgbaToTensor } from "@/services/tensor";

export interface PreprocessResult {
  /** NHWC float32 tensor, values scaled to [0, 1]. */
  tensor: Float32Array;
  /** URI of the resized 224 x 224 image, suitable for on-screen preview. */
  previewUri: string;
}

/** Resize to 224 x 224 (3.3.1) and return the JPEG bytes plus a preview URI. */
async function resizeToInput(uri: string): Promise<{ base64: string; uri: string }> {
  const result = await ImageManipulator.manipulateAsync(
    uri,
    [{ resize: { width: INPUT_WIDTH, height: INPUT_HEIGHT } }],
    {
      compress: 1,
      format: ImageManipulator.SaveFormat.JPEG,
      base64: true,
    },
  );

  if (!result.base64) {
    throw new Error("Image resize did not return base64 data.");
  }
  return { base64: result.base64, uri: result.uri };
}

/** Full pipeline: URI -> resized preview + normalised input tensor. */
export async function preprocessImage(uri: string): Promise<PreprocessResult> {
  const { base64, uri: previewUri } = await resizeToInput(uri);
  const jpegBytes = toByteArray(base64);
  const decoded = decodeJpeg(jpegBytes, { useTArray: true });

  if (decoded.width !== INPUT_WIDTH || decoded.height !== INPUT_HEIGHT) {
    throw new Error(
      `Resized image is ${decoded.width}x${decoded.height}, expected ` +
        `${INPUT_WIDTH}x${INPUT_HEIGHT}.`,
    );
  }

  return { tensor: rgbaToTensor(decoded.data), previewUri };
}
