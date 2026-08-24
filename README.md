# CassavaGuard

A mobile system for cassava disease detection and classification using a modified
EfficientNetB3 deep learning model and leaf image analysis.

This repository is the implementation of the methodology in **_A Mobile System for
Cassava Disease Detection and Classification Using a Modified EfficientNetB3 Deep
Learning Model and Leaf Image Analysis_** (Zubair Yahya, COS/23U/3597, Department of
Computer Science, Nigerian Army University Biu, 2026).

It contains three parts:

| Directory | What it is |
|---|---|
| [`model/`](model/) | The Python/TensorFlow training pipeline — data preparation, the modified EfficientNetB3 model, two-phase transfer learning, evaluation, and TensorFlow Lite / TensorFlow.js export. |
| [`mobile/`](mobile/) | **CassavaGuard**, the React Native app that runs the exported model on-device. |
| [`web/`](web/) | The same app in the browser: an installable, offline-capable web client that runs the same weights through TensorFlow.js. |

## What the system does

A farmer photographs a cassava leaf; the app classifies it into one of five
categories and shows a confidence score, the symptoms associated with that class,
and what to do about it — entirely on the phone, with no network connection. The
two clients share a taxonomy, a preprocessing contract and a set of weights, so
an installed app and a browser tab give the same answer for the same leaf.

| Code | Class |
|---|---|
| `CBB` | Cassava Bacterial Blight |
| `CBSD` | Cassava Brown Streak Disease |
| `CGM` | Cassava Green Mite Damage |
| `CMD` | Cassava Mosaic Disease |
| `Healthy` | Healthy leaf |

## The model

A single ImageNet-pretrained EfficientNetB3 backbone with a replaced, regularised
classification head (Figure 3.2 of the dissertation):

```
Input 300 x 300 x 3, pixels scaled to [0, 1]
  → EfficientNetB3 (≈12M params, stock top removed) → 10 x 10 x 1536
  → GlobalAveragePooling2D                          → 1536-d
  → Dense(512, ReLU) → Dropout(0.5)
  → Dense(5, softmax)
```

### What "modified" means

EfficientNetB3 as published is a 1000-class ImageNet classifier. Three changes adapt
it to cassava disease detection:

1. **Replaced top** — the original classifier is discarded and a regularised head
   (pooling → 512-unit ReLU bottleneck → dropout at 0.5 → 5-way softmax) is trained
   in its place.
2. **Rescaled input** — the network takes images in `[0, 1]` so the mobile client
   only divides by 255; the conversion back to the scale the ImageNet weights expect
   happens inside the graph.
3. **Partial fine-tuning** — only the upper 30% of the backbone is unfrozen in
   phase 2, with batch-normalisation statistics held fixed.

B3 sits where the EfficientNet compound-scaling curve still buys accuracy cheaply
while staying small enough to quantise to a phone-sized model. Its 300 × 300 native
resolution also preserves more fine leaf texture — the vein chlorosis of CBSD, the
speckling of CGM — than the 224 × 224 inputs smaller backbones use.

Training runs in two phases (Figure 3.5): the backbone frozen at LR 1e-3, then the
upper layers unfrozen at LR 1e-5, with early stopping on validation loss and class
weights to counter the heavy CMD imbalance in the dataset.

## Quick start

### Train the model

The practical route is the Colab notebook, which does everything from dataset
download to TFLite export:

**[`model/notebooks/CassavaGuard_Training.ipynb`](model/notebooks/CassavaGuard_Training.ipynb)**

Or locally:

```bash
cd model
pip install -r requirements.txt
# Place the Kaggle dataset in model/data/ first — see model/README.md
python -m cassavaguard.train --data-dir data --artifact-dir artifacts
python -m cassavaguard.evaluate --model artifacts/cassava_efficientnetb3.keras --data-dir data
python -m cassavaguard.export_tflite --model artifacts/cassava_efficientnetb3.keras --benchmark
```

### Run the app

```bash
cd mobile
npm install
npm run android      # or: npm run ios
```

`react-native-fast-tflite` contains native code, so the app needs a development
build — it will not run in Expo Go. See [`mobile/README.md`](mobile/README.md).

### Run the web app

```bash
cd web
npm install
npm run dev          # http://localhost:5173
```

Nothing native is involved, so this runs anywhere. `npm run build` produces a
static `dist/` for any host. See [`web/README.md`](web/README.md).

### Deploy a trained model to the clients

```bash
cd model
python -m cassavaguard.export_tflite --model artifacts/cassava_efficientnetb3.keras   # -> mobile/
pip install -r requirements-web.txt
python -m cassavaguard.export_tfjs   --model artifacts/cassava_efficientnetb3.keras   # -> web/
```

Both exporters write `labels.json` from the same `DataConfig`, and both clients
check it against their own taxonomy before running, so the three parts of the
system cannot drift apart.

Until a trained model is deployed, both clients run in a clearly-labelled
**demo mode**: the interface is fully usable but every result is marked as
placeholder output, never as a diagnosis.

## Tests

```bash
cd model  && pytest -m "not slow"    # 41 unit tests
cd model  && pytest -m slow          # end-to-end: train → evaluate → export → predict
cd mobile && npm test && npm run typecheck
cd web    && npm test && npm run typecheck    # 57 unit tests
```

## Already have a trained model?

If you trained EfficientNetB3 elsewhere, check that this pipeline's configuration
matches the weights before loading them:

```bash
cd model
python -m cassavaguard.inspect_model --model /path/to/your_model.keras
```

It prints the input resolution and the exact classification head, and ends with the
`config.py` values to set so the two agree. The head is configurable
(`ModelConfig.dense_units`, `dropout_rate`, `head_batch_norm`), so matching an
existing model is a config change, not a code change.

## Status

The pipeline and the app are complete and tested. Chapter Four of the write-up
contains projected placeholder values until the real run is done; the notebook prints
the real Tables 4.1/4.2 and saves the real Figures 4.1–4.4 to replace them.

## Layout

```
model/
  cassavaguard/
    config.py         Every hyperparameter, traceable to Chapter Three
    data.py           Dataset indexing, 70/15/15 stratified split, augmentation
    model.py          The modified EfficientNetB3 architecture
    inspect_model.py  Report the architecture of an existing trained file
    train.py          Two-phase transfer learning
    evaluate.py       Accuracy, P/R/F1, AUC-ROC (one-vs-rest), confusion matrix, latency
    baselines.py      Comparison backbones for the Section 4.5 benchmark
    export_tflite.py  Quantised TFLite conversion + labels.json
    export_tfjs.py    TensorFlow.js conversion for the web client
    predict.py        Single-image CLI inference
  notebooks/          Colab training notebook
  tests/              Unit and end-to-end tests

mobile/
  App.tsx             Navigation graph
  src/screens/        Home, Processing, Result, Treatment
  src/services/       Preprocessing, TFLite inference, history, reports
  src/constants/      Disease taxonomy, symptoms, treatment guidance
  assets/model/       Where the exported .tflite and labels.json go

web/
  index.html          The page; the app mounts into it
  src/screens/        Scan, Analysing, Diagnosis, History, Guide
  src/services/       Preprocessing, photo-quality checks, TensorFlow.js
                      inference, IndexedDB history, reports
  src/components/     Cards, banners, distribution bars, camera sheet
  public/model/       Where the exported TensorFlow.js model and labels.json go
```

## Acknowledgements

Dataset: Mwebaze et al. (2019), *Cassava 2019 Fine-Grained Visual Categorization
Challenge* — Makerere University AI Lab and IITA, distributed via Kaggle (CC BY 4.0).
Architecture: Tan & Le (2019), *EfficientNet: Rethinking Model Scaling for
Convolutional Neural Networks*.
