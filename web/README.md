# CassavaGuard — web client

The browser half of CassavaGuard. A farmer opens a page, photographs a cassava
leaf, and gets a diagnosis — with the modified EfficientNetB3 running inside the
page through TensorFlow.js. The photograph is never uploaded, and after the
first visit the app works with the network switched off.

It is the same system as [`../mobile/`](../mobile/): same taxonomy, same field
guidance, same weights, same 300 × 300 × 3 input contract. What differs is the
runtime (TensorFlow.js instead of TensorFlow Lite) and the reach — no store, no
install, no APK, on any phone with a browser.

## Quick start

```bash
npm install
npm run dev        # http://localhost:5173
```

Until a model is exported the app runs in clearly-labelled **demo mode**: every
screen works, and every result is marked as placeholder output rather than a
diagnosis.

## Deploying your trained model

```bash
cd ../model
pip install -r requirements-web.txt
python -m cassavaguard.export_tfjs --model artifacts/cassava_efficientnetb3.keras
```

That writes `model.json`, the weight shards and `labels.json` into
`public/model/`, where `npm run dev` picks them up on the next reload. The
exporter refuses to convert a model whose input resolution or class count
disagrees with `model/cassavaguard/config.py`, because the softmax is read
positionally and a mismatch would misdiagnose every leaf.

| Quantisation | Size | When |
|---|---|---|
| `--quantization float16` | ~24 MB | Default. Half the download, no measurable accuracy cost. |
| `--quantization uint8` | ~12 MB | Slow connections, if you have checked the accuracy cost. |
| `--quantization none` | ~48 MB | Verifying that a conversion is faithful. |

Then build and serve:

```bash
npm run build      # -> dist/
npm run preview
```

`dist/` is a static site: any host will do, and `base: "./"` in
`vite.config.ts` means a subdirectory works without a rebuild. The one server
requirement is **HTTPS**, which the live camera and the service worker both
need.

## How it works

| Step | Where |
|---|---|
| Camera or file picker | `src/components/CameraSheet.tsx`, `src/screens/ScanScreen.tsx` |
| Centre-crop, resize to 300 × 300, divide by 255 | `src/services/preprocess.ts`, `src/services/tensor.ts` |
| Blur / exposure / leaf-coverage checks | `src/services/quality.ts` |
| Inference through TensorFlow.js | `src/services/classifier.ts` |
| Renormalise and rank the softmax | `src/services/softmax.ts` |
| Save the scan to IndexedDB | `src/services/history.ts`, `src/services/storage.ts` |

### The photograph quality checks

A classifier returns a confident-looking softmax for a blurred, dark or leafless
photo, and the farmer has no way to tell the number is meaningless. Before the
result is shown, the same tensor the model sees is measured for sharpness
(variance of the Laplacian), exposure (mean luminance) and how much of the frame
is foliage, and anything wrong is said in plain language on the diagnosis
screen. Yellow-green leaves count as foliage, so mosaic disease does not trip the
coverage check.

### Offline

The service worker precaches the app shell (~200 KB) on first visit. The
TensorFlow.js runtime and the weights are cached on first use instead of being
precached, so a visitor never downloads tens of megabytes before they scan
anything, and every scan after the first works offline. The app is installable:
"Add to home screen" gives it an icon and a standalone window.

## Layout

```
src/
  constants/diseases.ts   The five conditions and the field guidance for each
  services/               Preprocessing, quality checks, inference, history
  components/             Cards, banners, bars, rows, tab bar, camera sheet
  screens/                Scan, Analysing, Diagnosis, History, Guide
  navigation.ts           Hash routes, so the back button behaves
  styles/global.css       The design tokens, mirroring mobile/src/theme.ts
public/model/             Where the exported model goes
tests/                    57 unit tests (Vitest)
```

## Tests

```bash
npm test           # 57 unit tests
npm run typecheck  # strict TypeScript, no emit
npm run build      # typecheck + production build
```

The suite covers the tensor contract, the softmax mapping, the quality
heuristics, history persistence, the shared report, hash routing, and the
class-order agreement between `labels.json` and the taxonomy — the check that
stops a re-exported model from silently shifting every diagnosis by one class.

## Browser support

Chrome, Edge, Firefox and Safari 15+, on Android and iOS. The live viewfinder
needs `getUserMedia` on a secure origin; where that is unavailable the camera
button falls back to the phone's own camera app, and everything else is
unaffected.
