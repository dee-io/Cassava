# CassavaGuard

A mobile system for cassava disease detection and classification using hybrid deep
learning and leaf image analysis.

This repository is the implementation of the methodology in **_A Mobile System for
Cassava Disease Detection and Classification Using Hybrid Deep Learning and Leaf
Image Analysis_** (Zubair Yahya, COS/23U/3597, Department of Computer Science,
Nigerian Army University Biu, 2026).

It contains two halves:

| Directory | What it is |
|---|---|
| [`model/`](model/) | The Python/TensorFlow training pipeline — data preparation, the hybrid model, two-phase transfer learning, evaluation, and TensorFlow Lite export. |
| [`mobile/`](mobile/) | **CassavaGuard**, the React Native app that runs the exported model on-device. |

## What the system does

A farmer photographs a cassava leaf; the app classifies it into one of five
categories and shows a confidence score, the symptoms associated with that class,
and what to do about it — entirely on the phone, with no network connection.

| Code | Class |
|---|---|
| `CBB` | Cassava Bacterial Blight |
| `CBSD` | Cassava Brown Streak Disease |
| `CGM` | Cassava Green Mite Damage |
| `CMD` | Cassava Mosaic Disease |
| `Healthy` | Healthy leaf |

## The model

Two ImageNet-pretrained backbones run in parallel and their pooled features are
fused by concatenation (Figure 3.1 of the dissertation):

```
Input 224 x 224 x 3, pixels scaled to [0, 1]
  ├── MobileNetV2   (3.4M params) → GlobalAveragePooling → 1280-d
  └── EfficientNetB0 (5.3M params) → GlobalAveragePooling → 1280-d
        → Concatenate → 2560-d
        → Dense(512, ReLU) → Dropout(0.5)
        → Dense(5, softmax)
```

MobileNetV2 contributes fine-grained local texture at very low cost; EfficientNetB0
contributes broader compound-scaled structure. Concatenation was chosen over
attention- or summation-based fusion because it adds no learnable parameters, which
matters when the target is a mid-range Android handset.

Training runs in two phases (Figure 3.5): both backbones frozen at LR 1e-3, then the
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
python -m cassavaguard.evaluate --model artifacts/cassava_hybrid.keras --data-dir data
python -m cassavaguard.export_tflite --model artifacts/cassava_hybrid.keras --benchmark
```

### Run the app

```bash
cd mobile
npm install
npm run android      # or: npm run ios
```

`react-native-fast-tflite` contains native code, so the app needs a development
build — it will not run in Expo Go. See [`mobile/README.md`](mobile/README.md).

Until a trained model is dropped into `mobile/assets/model/`, the app runs in a
clearly-labelled **demo mode**: the interface is fully usable but every result is
marked as placeholder output, never as a diagnosis.

## Tests

```bash
cd model  && pytest -m "not slow"    # 31 unit tests
cd model  && pytest -m slow          # end-to-end: train → evaluate → export → predict
cd mobile && npm test && npm run typecheck
```

## Status

The pipeline and the app are complete and tested. **The model has not been trained on
the real dataset yet** — that needs the Kaggle download and a GPU session. Chapter Four
of the write-up still contains projected placeholder values; the notebook prints the
real Tables 4.1/4.2 and saves the real Figures 4.1–4.4 to replace them.

## Layout

```
model/
  cassavaguard/
    config.py         Every hyperparameter, traceable to Chapter Three
    data.py           Dataset indexing, 70/15/15 stratified split, augmentation
    model.py          The hybrid architecture
    train.py          Two-phase transfer learning
    evaluate.py       Accuracy, P/R/F1, AUC-ROC (one-vs-rest), confusion matrix, latency
    baselines.py      Single-backbone baselines for the Section 4.5 comparison
    export_tflite.py  Quantised TFLite conversion + labels.json
    predict.py        Single-image CLI inference
  notebooks/          Colab training notebook
  tests/              Unit and end-to-end tests

mobile/
  App.tsx             Navigation graph
  src/screens/        Home, Processing, Result, Treatment
  src/services/       Preprocessing, TFLite inference, history, reports
  src/constants/      Disease taxonomy, symptoms, treatment guidance
  assets/model/       Where the exported .tflite and labels.json go
```

## Acknowledgements

Dataset: Mwebaze et al. (2019), *Cassava 2019 Fine-Grained Visual Categorization
Challenge* — Makerere University AI Lab and IITA, distributed via Kaggle (CC BY 4.0).
Architectures: Sandler et al. (2018) for MobileNetV2; Tan & Le (2019) for EfficientNet.
