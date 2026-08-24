/**
 * Image preprocessing in the browser, mirroring Sections 3.3.1 and 3.3.2.
 *
 * A photo from a phone camera is a multi-megapixel JPEG; the model wants a
 * 300 x 300 x 3 float tensor in [0, 1]. The resize is delegated to the canvas
 * (hardware-backed in every current browser) and only the already-small result
 * is read back as pixels.
 *
 * The crop is centred and square before the scale, so a leaf photographed in
 * portrait is not squashed into the square input — a distorted leaf changes
 * exactly the vein geometry the model classifies on.
 */

import { PREVIEW_QUALITY } from "../config";
import { INPUT_HEIGHT, INPUT_WIDTH, rgbaToTensor } from "./tensor";

export interface PreprocessResult {
  /** NHWC float32 tensor, values scaled to [0, 1]. */
  tensor: Float32Array;
  /** Data URL of the 300 x 300 image, for on-screen preview and history. */
  previewUri: string;
}

type Decoded = ImageBitmap | HTMLImageElement;

function dimensions(image: Decoded): { width: number; height: number } {
  return image instanceof HTMLImageElement
    ? { width: image.naturalWidth, height: image.naturalHeight }
    : { width: image.width, height: image.height };
}

/** Decode a picked file, honouring the EXIF orientation phones write. */
async function decode(source: Blob | string): Promise<Decoded> {
  if (typeof source !== "string" && typeof createImageBitmap === "function") {
    try {
      return await createImageBitmap(source, { imageOrientation: "from-image" });
    } catch {
      // Safari < 15 and some Android WebViews: fall through to the <img> path.
    }
  }

  const url = typeof source === "string" ? source : URL.createObjectURL(source);
  try {
    return await new Promise<HTMLImageElement>((resolve, reject) => {
      const image = new Image();
      image.decoding = "async";
      image.onload = () => resolve(image);
      image.onerror = () =>
        reject(new Error("That file could not be read as an image."));
      image.src = url;
    });
  } finally {
    if (typeof source !== "string") {
      // Revoking immediately is safe: decode() has already resolved by here.
      setTimeout(() => URL.revokeObjectURL(url), 0);
    }
  }
}

/** Full pipeline: picked file -> preview data URL + normalised input tensor. */
export async function preprocessImage(source: Blob | string): Promise<PreprocessResult> {
  const image = await decode(source);
  const { width, height } = dimensions(image);
  if (width === 0 || height === 0) {
    throw new Error("That image has no pixels to analyse.");
  }

  const canvas = document.createElement("canvas");
  canvas.width = INPUT_WIDTH;
  canvas.height = INPUT_HEIGHT;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  if (!context) throw new Error("This browser did not provide a 2D canvas context.");

  // Centre square crop, then scale to the model's input.
  const side = Math.min(width, height);
  context.drawImage(
    image as CanvasImageSource,
    (width - side) / 2,
    (height - side) / 2,
    side,
    side,
    0,
    0,
    INPUT_WIDTH,
    INPUT_HEIGHT,
  );
  if ("close" in image) image.close();

  const { data } = context.getImageData(0, 0, INPUT_WIDTH, INPUT_HEIGHT);
  return {
    tensor: rgbaToTensor(data),
    previewUri: canvas.toDataURL("image/jpeg", PREVIEW_QUALITY),
  };
}
