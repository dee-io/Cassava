/**
 * The contract between the Python and TypeScript halves of the system.
 *
 * The softmax output is positional: if the exported class order and the app's
 * taxonomy ever disagree, every diagnosis silently shifts by a class. That is
 * the kind of bug that survives a demo and ruins a field trial, so it fails
 * here, at build time, instead.
 */

import { describe, expect, it } from "vitest";

import labels from "../public/model/labels.json";
import { DISEASES, DISEASE_ORDER } from "../src/constants/diseases";
import { INPUT_CHANNELS, INPUT_HEIGHT, INPUT_WIDTH } from "../src/services/tensor";

describe("labels.json", () => {
  it("lists the classes in the taxonomy's order", () => {
    expect(labels.classes.map((entry) => entry.code)).toEqual(DISEASE_ORDER);
  });

  it("numbers the classes consecutively from zero", () => {
    expect(labels.classes.map((entry) => entry.index)).toEqual([0, 1, 2, 3, 4]);
  });

  it("names every class the taxonomy knows about", () => {
    for (const entry of labels.classes) {
      expect(Object.keys(DISEASES)).toContain(entry.code);
    }
  });

  it("agrees with the preprocessing geometry", () => {
    expect(labels.input.width).toBe(INPUT_WIDTH);
    expect(labels.input.height).toBe(INPUT_HEIGHT);
    expect(labels.input.channels).toBe(INPUT_CHANNELS);
  });

  it("expects the normalisation the app performs", () => {
    expect(labels.input.normalization).toBe("pixel / 255.0");
  });

  it("has one output score per class", () => {
    expect(labels.output.size).toBe(DISEASE_ORDER.length);
    expect(labels.output.activation).toBe("softmax");
  });
});

describe("taxonomy", () => {
  it("marks exactly one class healthy", () => {
    const healthy = DISEASE_ORDER.filter((code) => DISEASES[code].healthy);
    expect(healthy).toEqual(["Healthy"]);
  });

  it("gives every class symptoms and actions to show", () => {
    for (const code of DISEASE_ORDER) {
      expect(DISEASES[code].symptoms.length).toBeGreaterThan(0);
      expect(DISEASES[code].actions.length).toBeGreaterThan(0);
      expect(DISEASES[code].summary.length).toBeGreaterThan(40);
    }
  });
});
