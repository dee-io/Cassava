import labels from "../assets/model/labels.json";
import { DISEASES, DISEASE_ORDER } from "../src/constants/diseases";
import { INPUT_HEIGHT, INPUT_WIDTH } from "../src/services/tensor";

/**
 * labels.json is written by the Python exporter. If these drift apart, every
 * prediction shifts class silently, so the mismatch is caught here rather than
 * in the field.
 */
describe("model/app taxonomy contract", () => {
  it("uses the same class order as the exported model", () => {
    expect(labels.classes.map((entry) => entry.code)).toEqual(DISEASE_ORDER);
  });

  it("uses the same human-readable names", () => {
    for (const entry of labels.classes) {
      expect(DISEASES[entry.code as keyof typeof DISEASES].label).toBe(entry.label);
    }
  });

  it("indexes classes contiguously from zero", () => {
    expect(labels.classes.map((entry) => entry.index)).toEqual([0, 1, 2, 3, 4]);
  });

  it("is exported at EfficientNetB3's native 300 x 300 resolution", () => {
    expect(labels.input.width).toBe(300);
    expect(labels.input.height).toBe(300);
    expect(labels.input.channels).toBe(3);
  });

  it("drives the preprocessing pipeline's input geometry", () => {
    expect(INPUT_WIDTH).toBe(labels.input.width);
    expect(INPUT_HEIGHT).toBe(labels.input.height);
    expect(labels.input.normalization).toBe("pixel / 255.0");
  });

  it("expects a softmax output of five classes", () => {
    expect(labels.output.size).toBe(DISEASE_ORDER.length);
    expect(labels.output.activation).toBe("softmax");
  });
});

describe("disease taxonomy", () => {
  it("describes symptoms and treatment for every class", () => {
    for (const code of DISEASE_ORDER) {
      const disease = DISEASES[code];
      expect(disease.symptoms.length).toBeGreaterThan(0);
      expect(disease.treatment.length).toBeGreaterThan(0);
      expect(disease.label).not.toHaveLength(0);
    }
  });

  it("marks exactly one class as healthy", () => {
    expect(DISEASE_ORDER.filter((code) => DISEASES[code].healthy)).toEqual(["Healthy"]);
  });
});
