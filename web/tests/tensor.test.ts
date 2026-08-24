import { describe, expect, it } from "vitest";

import {
  INPUT_CHANNELS,
  INPUT_HEIGHT,
  INPUT_SIZE,
  INPUT_WIDTH,
  rgbaToTensor,
} from "../src/services/tensor";

function rgbaFrame(fill: [number, number, number, number]): Uint8ClampedArray {
  const bytes = new Uint8ClampedArray(INPUT_WIDTH * INPUT_HEIGHT * 4);
  for (let pixel = 0; pixel < INPUT_WIDTH * INPUT_HEIGHT; pixel += 1) {
    bytes.set(fill, pixel * 4);
  }
  return bytes;
}

describe("rgbaToTensor", () => {
  it("produces one float per channel per pixel", () => {
    expect(rgbaToTensor(rgbaFrame([0, 0, 0, 255]))).toHaveLength(INPUT_SIZE);
    expect(INPUT_SIZE).toBe(INPUT_WIDTH * INPUT_HEIGHT * INPUT_CHANNELS);
  });

  it("scales each channel into [0, 1] by dividing by 255", () => {
    const tensor = rgbaToTensor(rgbaFrame([255, 128, 0, 255]));
    expect(tensor[0]).toBeCloseTo(1, 6);
    expect(tensor[1]).toBeCloseTo(128 / 255, 6);
    expect(tensor[2]).toBeCloseTo(0, 6);
  });

  it("drops the alpha channel rather than feeding it to the model", () => {
    const opaque = rgbaToTensor(rgbaFrame([10, 20, 30, 255]));
    const transparent = rgbaToTensor(rgbaFrame([10, 20, 30, 0]));
    expect(Array.from(opaque.slice(0, 9))).toEqual(Array.from(transparent.slice(0, 9)));
  });

  it("keeps pixels in row-major NHWC order", () => {
    const bytes = rgbaFrame([0, 0, 0, 255]);
    // Second pixel of the first row, pure red.
    bytes.set([255, 0, 0, 255], 4);
    const tensor = rgbaToTensor(bytes);
    expect(tensor[INPUT_CHANNELS]).toBeCloseTo(1, 6);
    expect(tensor[0]).toBeCloseTo(0, 6);
  });

  it("refuses a frame that is too small to be the model's input", () => {
    expect(() => rgbaToTensor(new Uint8ClampedArray(64))).toThrow(/Expected at least/);
  });
});
