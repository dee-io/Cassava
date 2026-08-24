# CassavaGuard — model pipeline

Implementation of Chapter Three of the dissertation: a **modified EfficientNetB3**
classifier for cassava leaf disease. Every hyperparameter lives in
[`cassavaguard/config.py`](cassavaguard/config.py) and carries a comment pointing at
the section it comes from.

## The architecture

```
Input 300 x 300 x 3, pixels in [0, 1]
  → Rescaling to [0, 255]                    (what the ImageNet weights expect)
  → EfficientNetB3, include_top=False        → 10 x 10 x 1536
  → GlobalAveragePooling2D                   → 1536-d
  → [BatchNormalization]                       (optional, off by default)
  → Dense(512, ReLU) → Dropout(0.5)
  → Dense(5, softmax)
```

The three modifications to the stock network — replaced top, rescaled input, partial
fine-tuning — are documented at the head of
[`cassavaguard/model.py`](cassavaguard/model.py).

## Install

```bash
pip install -r requirements.txt
```

`keras` is pinned alongside `tensorflow`: TFLite conversion is sensitive to the
pairing, and an unpinned `keras` resolves to a release whose converter aborts the
process (see *Troubleshooting* below).

## Get the dataset (Section 3.2)

The Kaggle *Cassava Leaf Disease Classification* dataset — 21,397 expert-labelled
images from farms in Uganda and Tanzania, compiled by IITA with the Makerere
University AI Lab.

```bash
kaggle competitions download -c cassava-leaf-disease-classification -p data
cd data && unzip cassava-leaf-disease-classification.zip
```

Either on-disk layout works; the loader detects which one it has:

```
data/train.csv + data/train_images/     # Kaggle competition layout
data/CBB/ data/CBSD/ data/CGM/ data/CMD/ data/Healthy/    # folder per class
```

Class indices follow the competition's own `label_num_to_disease_map.json`, so
`train.csv` labels are used as-is: `0=CBB, 1=CBSD, 2=CGM, 3=CMD, 4=Healthy`.

## Train

```bash
python -m cassavaguard.train --data-dir data --artifact-dir artifacts --mixed-precision
```

At 300 x 300 the backbone uses noticeably more GPU memory than a 224 x 224 model. If
a T4 runs out, drop `--batch-size` to 16 before reducing the input size — resolution
is where B3's advantage on fine leaf texture comes from.

Writes to `artifacts/`: the trained model, `splits.json` (so evaluation reuses the
exact test set), per-phase history CSVs, the merged `history.json`, and the computed
class weights.

Useful flags: `--batch-size`, `--epochs-phase1`, `--epochs-phase2`, `--lr-phase1`,
`--lr-phase2`, `--seed`, `--no-class-weights`.

## Evaluate

```bash
python -m cassavaguard.evaluate \
    --model artifacts/cassava_efficientnetb3.keras \
    --data-dir data \
    --splits artifacts/splits.json
```

Prints Tables 4.1 and 4.2 and writes `artifacts/evaluation.json` plus the figures:

- `fig3.4_class_distribution.png` — the dataset imbalance
- `fig4.1_learning_curves.png` — accuracy/loss, with the phase boundary marked
- `fig4.2_confusion_matrix.png` — counts and per-class proportions
- `fig4.4_roc_curves.png` — one-vs-rest ROC with per-class AUC

Pass `--splits artifacts/splits.json` so the test set matches the training run;
without it the split is regenerated (deterministic for a given `--seed`, but a
different seed silently leaks training images into the test set).

## Baselines (Objective 3 / Section 4.5)

```bash
python -m cassavaguard.baselines --data-dir data --artifact-dir artifacts \
    --proposed-model artifacts/cassava_efficientnetb3.keras
```

Trains the same classification head on EfficientNetB0, MobileNetV2, ResNet-50 and
VGG-16 under identical data and hyperparameters, so the advantage of the modified
EfficientNetB3 is measured rather than asserted. Writes
`artifacts/figures/fig4.3_comparison.png` and `baseline_comparison.json`.

Each baseline applies its own family's `preprocess_input`, so no architecture is
handicapped by being fed the wrong input scale.

## Export for the app (Section 3.8)

```bash
python -m cassavaguard.export_tflite \
    --model artifacts/cassava_efficientnetb3.keras \
    --output-dir ../mobile/assets/model \
    --benchmark
```

Writes `cassava_efficientnetb3.tflite` and `labels.json`. `labels.json` is the contract
between this pipeline and the app: class order, input geometry, and the
normalisation rule. The app *reads its input resolution from this file*, so changing
`DataConfig.image_size` and re-exporting is all it takes to retarget both halves of
the system. The app's test suite asserts against it, so a taxonomy change on one side
fails the build on the other instead of silently shifting every prediction.

Dynamic-range quantisation is on by default (~4x smaller, negligible accuracy loss).
`--int8` does full integer quantisation and needs `--data-dir` for calibration images.

## Predict a single image

```bash
python -m cassavaguard.predict leaf.jpg --model artifacts/cassava_efficientnetb3.keras
python -m cassavaguard.predict leaf.jpg --model ../mobile/assets/model/cassava_efficientnetb3.tflite
```

## Inspect an existing trained model

If a model was trained elsewhere, this reports what it actually contains — input
resolution, backbone, and the exact head — and prints the `config.py` values needed
to match it:

```bash
python -m cassavaguard.inspect_model --model /path/to/your_model.keras
python -m cassavaguard.inspect_model --model exported.tflite      # tensor shapes only
```

The head is configurable (`ModelConfig.dense_units`, `dropout_rate`,
`head_batch_norm`), so aligning this pipeline with existing weights is a config
change rather than a code change.

## Tests

```bash
pytest -m "not slow"   # 34 unit tests
pytest -m slow         # end-to-end on synthetic data, ~2.5 minutes
```

The slow suite trains, evaluates, exports to TFLite and checks that the quantised
model still picks the same class as the Keras model for the same image.

## Notes and gotchas

**Backbone input scale.** Section 3.3.2 fixes the model's external input at `[0, 1]`
so the app only has to divide by 255. Keras' EfficientNet normalises internally and
expects raw-scale pixels, so a `Rescaling(255.0)` layer sits inside the graph. Feeding
the backbone raw `[0, 1]` would degrade the ImageNet features it was initialised with.

**Input resolution.** 300 × 300 is EfficientNetB3's native training resolution.
Running B3 at 224 × 224 works but discards the extra detail that justifies choosing B3
over a smaller family member.

**BatchNorm during fine-tuning.** Kept frozen in phase 2. Letting the running
statistics update on batches of 32 at LR 1e-5 destabilises transfer learning.

**Class weighting** is applied as per-sample weights on the training dataset, which
is mathematically identical to Keras's `class_weight` but behaves consistently across
Keras 2 and 3 with one-hot targets and `tf.data` inputs.

**Troubleshooting: `LLVM ERROR: Failed to infer result type(s)` during export.**
Your Keras is newer than the pin. `TFLiteConverter.from_keras_model` aborts the
process on Keras 3 rather than raising; the exporter routes around this by exporting
a SavedModel first, but a mismatched install can still break. `pip install -r
requirements.txt` resolves it.
