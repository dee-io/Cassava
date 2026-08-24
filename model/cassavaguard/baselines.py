"""Baseline benchmarking for Objective 3 / Section 4.5.

Trains the same classification head on a range of standard backbones under
identical data, splits and hyperparameters, so the advantage of the modified
EfficientNetB3 is measured rather than asserted. The comparison set covers the
architectures reviewed in Chapter Two: a smaller member of the same family
(EfficientNetB0), a mobile-first network (MobileNetV2), and the VGG-16 and
ResNet-50 models used by Shaik et al. (2024) and Snigdha et al. (2025).
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any, Callable

from tensorflow import keras
from tensorflow.keras import layers

from .config import NUM_CLASSES, Config, DataConfig, ModelConfig, TrainConfig
from .data import DatasetSplits, build_dataset, compute_class_weights, load_splits
from .evaluate import classification_report, evaluate, predict_split
from .model import compile_model
from .train import apply_class_weights, build_callbacks

LOGGER = logging.getLogger(__name__)

#: Each entry pairs a constructor with the preprocessing its ImageNet weights
#: expect, applied to pixels already rescaled from [0, 1] back to [0, 255].
BACKBONES: dict[str, tuple[Callable[..., keras.Model], Callable]] = {
    "efficientnetb0": (
        keras.applications.EfficientNetB0,
        keras.applications.efficientnet.preprocess_input,
    ),
    "efficientnetb3": (
        keras.applications.EfficientNetB3,
        keras.applications.efficientnet.preprocess_input,
    ),
    "mobilenetv2": (
        keras.applications.MobileNetV2,
        keras.applications.mobilenet_v2.preprocess_input,
    ),
    "resnet50": (
        keras.applications.ResNet50,
        keras.applications.resnet50.preprocess_input,
    ),
    "vgg16": (keras.applications.VGG16, keras.applications.vgg16.preprocess_input),
}


def build_baseline_model(
    name: str, data_cfg: DataConfig, model_cfg: ModelConfig
) -> keras.Model:
    """The proposed model's head, fed by a different backbone."""
    if name not in BACKBONES:
        raise ValueError(f"Unknown baseline {name!r}; choose from {sorted(BACKBONES)}")
    constructor, preprocess_input = BACKBONES[name]

    backbone = constructor(
        input_shape=data_cfg.input_shape, include_top=False, weights=model_cfg.weights
    )
    backbone.trainable = False

    inputs = keras.Input(shape=data_cfg.input_shape, name="leaf_image")
    x = layers.Rescaling(255.0, name="to_raw_scale")(inputs)
    x = layers.Lambda(preprocess_input, name=f"{name}_preprocess")(x)
    x = layers.GlobalAveragePooling2D(name="global_pool")(backbone(x, training=False))

    if model_cfg.head_batch_norm:
        x = layers.BatchNormalization(name="head_batch_norm")(x)
    if model_cfg.dense_units > 0:
        x = layers.Dense(model_cfg.dense_units, activation="relu", name="dense_1")(x)

    x = layers.Dropout(model_cfg.dropout_rate, name="dropout_1")(x)
    outputs = layers.Dense(NUM_CLASSES, activation="softmax", name="predictions")(x)
    return keras.Model(inputs, outputs, name=f"baseline_{name}")


def run_baseline(
    name: str, config: Config, splits: DatasetSplits, artifact_dir: Path
) -> dict[str, Any]:
    data_cfg, train_cfg = config.data, config.train
    artifact_dir.mkdir(parents=True, exist_ok=True)

    train_ds = build_dataset(
        splits.train, data_cfg, batch_size=train_cfg.batch_size, training=True
    )
    val_ds = build_dataset(
        splits.val, data_cfg, batch_size=train_cfg.batch_size, training=False
    )
    if train_cfg.use_class_weights:
        train_ds = apply_class_weights(train_ds, compute_class_weights(splits.train.labels))

    model = build_baseline_model(name, data_cfg, config.model)
    compile_model(model, train_cfg.lr_phase1, loss=train_cfg.loss)
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=train_cfg.epochs_phase1,
        callbacks=build_callbacks(train_cfg, artifact_dir, f"baseline_{name}"),
        verbose=1,
    )

    y_true, probabilities = predict_split(model, splits.test, data_cfg, train_cfg.batch_size)
    report = classification_report(y_true, probabilities.argmax(axis=1))
    LOGGER.info("Baseline %s test accuracy: %.4f", name, report["accuracy"])
    return {
        "accuracy": report["accuracy"],
        "weighted_f1": report["weighted_avg"]["f1"],
        "parameters": int(model.count_params()),
        "report": report,
    }


def plot_comparison(results: dict[str, dict[str, Any]], destination: Path) -> Path:
    """Figure 4.3 - proposed model against the baseline architectures."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = list(results)
    accuracies = [results[name]["accuracy"] * 100 for name in names]
    colours = ["#0f6b45" if name == "proposed" else "#8fb3c7" for name in names]

    figure, axis = plt.subplots(figsize=(8, 4.5))
    bars = axis.bar(names, accuracies, color=colours)
    axis.bar_label(bars, fmt="%.1f%%", fontsize=9)
    axis.set_ylabel("Test accuracy (%)")
    axis.set_ylim(0, 100)
    axis.set_title("Figure 4.3: Proposed model vs baseline architectures")
    axis.grid(axis="y", alpha=0.3)
    plt.setp(axis.get_xticklabels(), rotation=20, ha="right")
    figure.tight_layout()

    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=150)
    plt.close(figure)
    return destination


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    defaults = Config()
    parser = argparse.ArgumentParser(description="Train and score the baseline models.")
    parser.add_argument("--data-dir", type=Path, default=defaults.data.data_dir)
    parser.add_argument("--artifact-dir", type=Path, default=defaults.train.artifact_dir)
    parser.add_argument("--epochs", type=int, default=defaults.train.epochs_phase1)
    parser.add_argument(
        "--baselines",
        nargs="+",
        default=["efficientnetb0", "mobilenetv2", "resnet50", "vgg16"],
        choices=sorted(BACKBONES),
    )
    parser.add_argument(
        "--proposed-model",
        type=Path,
        default=None,
        help="Trained EfficientNetB3 .keras model to score alongside the baselines.",
    )
    args = parser.parse_args(argv)

    config = Config(
        data=DataConfig(data_dir=args.data_dir),
        train=TrainConfig(epochs_phase1=args.epochs, artifact_dir=args.artifact_dir),
    )
    splits = load_splits(config.data)
    results = {
        name: run_baseline(name, config, splits, Path(args.artifact_dir) / "baselines")
        for name in args.baselines
    }

    if args.proposed_model:
        proposed = keras.models.load_model(args.proposed_model)
        scored = evaluate(
            proposed, splits, config, artifact_dir=Path(args.artifact_dir) / "proposed"
        )
        results["proposed"] = {
            "accuracy": scored["test_accuracy"],
            "weighted_f1": scored["classification_report"]["weighted_avg"]["f1"],
            "parameters": int(proposed.count_params()),
        }

    destination = Path(args.artifact_dir) / "baseline_comparison.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(results, indent=2), encoding="utf-8")
    plot_comparison(results, Path(args.artifact_dir) / "figures" / "fig4.3_comparison.png")

    print(json.dumps({k: {"accuracy": v["accuracy"]} for k, v in results.items()}, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
