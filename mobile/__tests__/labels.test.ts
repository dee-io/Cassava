import labels from "../assets/model/labels.json";
import { DISEASES, DISEASE_ORDER, URGENCY_LABEL } from "../src/constants/diseases";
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

  it("names CGM as green mottle, matching the dataset's own label", () => {
    // The dataset labels CGM "Cassava Green Mottle" (a virus). Calling it green
    // mite would name a different organism than the model was trained on.
    const cgm = labels.classes.find((entry) => entry.code === "CGM");
    expect(cgm?.label).toBe("Cassava Green Mottle");
    expect(DISEASES.CGM.fullName).toBe("Cassava Green Mottle");
  });
});

describe("disease taxonomy", () => {
  it("gives every class a name, symptoms and actions", () => {
    for (const code of DISEASE_ORDER) {
      const disease = DISEASES[code];
      expect(disease.name.length).toBeGreaterThan(0);
      expect(disease.fullName.length).toBeGreaterThan(0);
      expect(disease.summary.length).toBeGreaterThan(0);
      expect(disease.symptoms.length).toBeGreaterThan(0);
      expect(disease.actions.length).toBeGreaterThan(0);
    }
  });

  it("marks exactly one class as healthy", () => {
    expect(DISEASE_ORDER.filter((code) => DISEASES[code].healthy)).toEqual(["Healthy"]);
  });

  it("keeps disease codes out of the display names", () => {
    // A farmer reads "Mosaic Disease", never "CMD".
    for (const code of DISEASE_ORDER) {
      expect(DISEASES[code].name).not.toMatch(/\b(CBB|CBSD|CGM|CMD)\b/);
    }
  });

  it("assigns an urgency that has a label", () => {
    for (const code of DISEASE_ORDER) {
      expect(URGENCY_LABEL[DISEASES[code].urgency]).toBeTruthy();
    }
    expect(DISEASES.Healthy.urgency).toBe("none");
    expect(DISEASES.CMD.urgency).toBe("act-now");
  });
});
