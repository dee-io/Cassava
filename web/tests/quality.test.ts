/**
 * The quality checks exist so an unusable photograph is explained rather than
 * silently classified, so the tests are about the four things that make a
 * photograph unusable, not about the exact numbers.
 */

import { describe, expect, it } from "vitest";

import { inspect, measure } from "../src/services/quality";
import { INPUT_CHANNELS, INPUT_HEIGHT, INPUT_WIDTH } from "../src/services/tensor";

/** Build a tensor from a function returning 0-255 RGB for each pixel. */
function frame(
  paint: (x: number, y: number) => [number, number, number],
): Float32Array {
  const tensor = new Float32Array(INPUT_WIDTH * INPUT_HEIGHT * INPUT_CHANNELS);
  for (let y = 0; y < INPUT_HEIGHT; y += 1) {
    for (let x = 0; x < INPUT_WIDTH; x += 1) {
      const [r, g, b] = paint(x, y);
      const at = (y * INPUT_WIDTH + x) * INPUT_CHANNELS;
      tensor[at] = r / 255;
      tensor[at + 1] = g / 255;
      tensor[at + 2] = b / 255;
    }
  }
  return tensor;
}

/** A sharp, well-lit, leaf-filled photograph: fine texture in green. */
const sharpLeaf = frame((x, y) => {
  const green = (x + y) % 2 === 0 ? 120 : 175;
  return [green * 0.6, green, green * 0.4];
});

/** The same leaf, out of focus: colour varies only across the whole frame. */
const blurredLeaf = frame((x) => {
  const green = 120 + (x / INPUT_WIDTH) * 55;
  return [green * 0.6, green, green * 0.4];
});

describe("measure", () => {
  it("scores a textured frame as sharper than a smooth one", () => {
    expect(measure(sharpLeaf).focus).toBeGreaterThan(measure(blurredLeaf).focus);
  });

  it("reports mean luminance on the 0-255 scale", () => {
    const grey = frame(() => [128, 128, 128]);
    expect(measure(grey).brightness).toBeCloseTo(128, 0);
  });

  it("counts green and yellow-green as foliage, sky and skin as not", () => {
    expect(measure(sharpLeaf).foliage).toBeGreaterThan(0.9);
    // Mosaic disease turns leaves yellow-green — that must still read as a leaf.
    expect(measure(frame(() => [230, 220, 80])).foliage).toBeGreaterThan(0.9);
    expect(measure(frame(() => [120, 160, 220])).foliage).toBeLessThan(0.1);
    expect(measure(frame(() => [222, 165, 140])).foliage).toBeLessThan(0.1);
  });

  it("refuses a tensor that is not the model's input", () => {
    expect(() => measure(new Float32Array(12))).toThrow(/Expected a/);
  });
});

describe("inspect", () => {
  it("says nothing about a sharp, well-lit leaf", () => {
    expect(inspect(sharpLeaf)).toEqual([]);
  });

  it("reports an out-of-focus photograph", () => {
    expect(inspect(blurredLeaf).map((hint) => hint.code)).toContain("focus");
  });

  it("reports a photograph taken in the dark", () => {
    const dark = frame((x, y) => {
      const green = (x + y) % 2 === 0 ? 20 : 40;
      return [green * 0.6, green, green * 0.4];
    });
    expect(inspect(dark).map((hint) => hint.code)).toContain("dark");
  });

  it("reports a photograph washed out by glare", () => {
    const glare = frame((x, y) => ((x + y) % 2 === 0 ? [235, 245, 230] : [250, 255, 245]));
    expect(inspect(glare).map((hint) => hint.code)).toContain("bright");
  });

  it("reports a frame with no leaf in it", () => {
    const sky = frame((x, y) => {
      const blue = (x + y) % 2 === 0 ? 180 : 225;
      return [blue * 0.6, blue * 0.75, blue];
    });
    expect(inspect(sky).map((hint) => hint.code)).toContain("coverage");
  });

  it("leads with the fault that invalidates the reading, and shows at most two", () => {
    const darkSky = frame((x) => {
      const blue = 30 + (x / INPUT_WIDTH) * 10;
      return [blue * 0.5, blue * 0.7, blue];
    });
    const hints = inspect(darkSky);
    expect(hints.length).toBeLessThanOrEqual(2);
    expect(hints[0]!.code).toBe("coverage");
    expect(hints[0]!.tone).toBe("warn");
  });
});
