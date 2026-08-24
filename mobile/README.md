# CassavaGuard — React Native app

The mobile half of the system (Objective 4, Figure 3.6). Cross-platform Expo /
React Native, running the quantised **modified EfficientNetB3** model on-device
through TensorFlow Lite — no server, no network, which is the point: the farmers this
targets often have neither (Section 1.6).

## Screens

Three tabs, with the two per-leaf screens stacked above them:

| Screen | What it does |
|---|---|
| **Scan** (tab) | Photograph a leaf or pick one, with the capture tips that decide whether a photo is usable. |
| **History** (tab) | Every scan kept on the phone, counted healthy against diseased. |
| **Guide** (tab) | All five conditions with urgency badges — read before scouting, not after. |
| **Analysing** | Preview and progress while the model runs. |
| **Diagnosis** | Verdict, urgency, all five classes, and what to do now. |

### Naming

The interface never shows the model's class codes. A farmer reads
"Mosaic Disease", not "CMD" — the codes stay in `labels.json` and the model
contract. A test enforces this.

`CGM` is **Cassava Green Mottle**, matching the Kaggle dataset's own label. It is
not the cassava green mite: that is a different organism, and naming it that way
would describe something the model was never trained on.

## Setup

```bash
npm install
npm run android        # or: npm run ios
```

**This needs a development build, not Expo Go.** `react-native-fast-tflite` ships
native code, so the prebuilt Expo Go client cannot load it:

```bash
npx expo prebuild
npm run android
```

## Bundling a trained model

The app expects two files in `assets/model/`:

| File | Source |
|---|---|
| `cassava_efficientnetb3.tflite` | `python -m cassavaguard.export_tflite …` |
| `labels.json` | written by the same command |

Trained models are large binaries and are not committed. `npm start` / `npm run
android` run `scripts/ensure-model.js` first, which writes a placeholder if the model
is missing — Metro resolves `require()` at bundle time, so without the file the build
would fail outright instead of degrading.

### Demo mode

With only the placeholder present, the app loads and every screen works, but
predictions come from `demoClassifier.ts` — a deterministic hash of the image, **not
a classifier**. This is flagged three ways: a banner on the home screen, a warning on
the result screen, and a `MODE: DEMO` line in the shared report. Drop in a real
`.tflite` and the app switches to genuine inference automatically.

## How inference works

```
Camera / gallery URI
  → expo-image-manipulator resizes to 300 x 300   (Section 3.3.1, native, fast)
  → jpeg-js decodes to RGBA
  → rgbaToTensor drops alpha, divides by 255       (Section 3.3.2)
  → react-native-fast-tflite runs the model
  → softmax renormalised, mapped onto the taxonomy
```

Only the already-resized image is decoded in JavaScript; resizing the multi-megapixel
original happens in native code.

**The input resolution is not hard-coded.** `tensor.ts` reads it from
`assets/model/labels.json`, which the Python exporter writes from the same config the
model was trained with — so re-exporting at a different resolution retargets the app
automatically. `classifier.ts` additionally validates the class order, geometry and
normalisation rule at load and throws if any of them disagree, because a silent
mismatch would shift every prediction by one class.

## Tests

```bash
npm test            # 29 tests over the pure logic
npm run typecheck   # tsc --noEmit, strict
```

The pure, testable logic (`tensor.ts`, `softmax.ts`, `report.ts`,
`demoClassifier.ts`) is deliberately kept free of native imports so it can be tested
in plain Node without mocking the Expo runtime.

`__tests__/labels.test.ts` is the cross-language guard: it asserts that the taxonomy
the app renders matches the one the Python exporter wrote.

## Layout

```
App.tsx                     Navigation graph
src/theme.ts                Colours, spacing, type scale
src/config.ts               Build-time switches (history size, latency target)
src/navigation.ts           Typed route params
src/constants/diseases.ts   Taxonomy, symptoms, treatment guidance
src/services/
  classifier.ts             TFLite loading + inference, demo fallback
  preprocess.ts             Resize + decode (native deps)
  tensor.ts                 Pure RGBA → normalised tensor (geometry from labels.json)
  softmax.ts                Output vector → taxonomy mapping
  demoClassifier.ts         Placeholder backend, clearly labelled
  history.ts                On-device recent scans (AsyncStorage)
  imageSource.ts            Camera / gallery permissions and picking
  report.ts                 Shareable text report
src/components/             Header, buttons, confidence bar, banners
```

## Notes

- **Nothing leaves the device.** Scans are stored locally via AsyncStorage and capped
  at 25 entries. The share sheet is the only outbound path, and the farmer triggers it.
- **Low-confidence results** (below 60%) are shown with guidance to re-photograph
  rather than as a firm diagnosis.
- **Latency** is measured per scan and shown on the result screen, flagged when it
  exceeds the 500 ms target of Section 3.7 — that is the number to report in Chapter Four.
