import { INPUT_CHANNELS, INPUT_HEIGHT, INPUT_SIZE, INPUT_WIDTH, rgbaToTensor } from "../src/services/tensor";

describe("rgbaToTensor", () => {
  const pixelCount = INPUT_WIDTH * INPUT_HEIGHT;

  function makeRgba(fill: (index: number) => [number, number, number, number]): Uint8Array {
    const rgba = new Uint8Array(pixelCount * 4);
    for (let i = 0; i < pixelCount; i += 1) {
      const [r, g, b, a] = fill(i);
      rgba[i * 4] = r;
      rgba[i * 4 + 1] = g;
      rgba[i * 4 + 2] = b;
      rgba[i * 4 + 3] = a;
    }
    return rgba;
  }

  it("produces an NHWC float tensor of the model's input size", () => {
    const tensor = rgbaToTensor(makeRgba(() => [255, 128, 0, 255]));

    expect(tensor).toBeInstanceOf(Float32Array);
    expect(tensor.length).toBe(INPUT_SIZE);
    expect(INPUT_SIZE).toBe(INPUT_WIDTH * INPUT_HEIGHT * INPUT_CHANNELS);
  });

  it("normalises to [0, 1] by dividing by 255 (Section 3.3.2)", () => {
    const tensor = rgbaToTensor(makeRgba(() => [255, 128, 0, 255]));

    expect(tensor[0]).toBeCloseTo(1.0);
    expect(tensor[1]).toBeCloseTo(128 / 255);
    expect(tensor[2]).toBeCloseTo(0.0);
    expect(Math.min(...tensor.slice(0, 3000))).toBeGreaterThanOrEqual(0);
    expect(Math.max(...tensor.slice(0, 3000))).toBeLessThanOrEqual(1);
  });

  it("drops the alpha channel", () => {
    // Fully transparent pixels must still contribute their RGB values.
    const tensor = rgbaToTensor(makeRgba(() => [10, 20, 30, 0]));

    expect(tensor[0]).toBeCloseTo(10 / 255);
    expect(tensor[1]).toBeCloseTo(20 / 255);
    expect(tensor[2]).toBeCloseTo(30 / 255);
  });

  it("keeps pixels in row-major order", () => {
    const tensor = rgbaToTensor(makeRgba((i) => [i % 256, 0, 0, 255]));

    expect(tensor[0]).toBeCloseTo(0);
    expect(tensor[INPUT_CHANNELS]).toBeCloseTo(1 / 255);
    expect(tensor[2 * INPUT_CHANNELS]).toBeCloseTo(2 / 255);
  });

  it("rejects a buffer that is too small instead of emitting garbage", () => {
    expect(() => rgbaToTensor(new Uint8Array(100))).toThrow(/Expected at least/);
  });

  it("accepts Uint8ClampedArray, which is what JPEG decoders return", () => {
    const rgba = new Uint8ClampedArray(makeRgba(() => [64, 64, 64, 255]));
    expect(rgbaToTensor(rgba)[0]).toBeCloseTo(64 / 255);
  });
});
