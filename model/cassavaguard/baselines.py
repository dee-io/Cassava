"""Baseline benchmarking for Objective 3 / Section 4.5.

Trains the same classification head on each single backbone (MobileNetV2 alone,
EfficientNetB0 alone) under identical data, splits and hyperparameters, so the
contribution of the hybrid fusion can be attributed rather than assumed.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

from tensorflow import keras
from tensorflow.keras import layers

from .config import NUM_CLASSES, Config, DataConfig, ModelConfig, TrainConfig
from .data import DatasetSplits, build_dataset, compute_class_weights, load_splits
from .evaluate import classification_report, evaluate, predict_split
from .model import compile_model
from .train import apply_class_weights, build_callbacks

LOGGER = logging.getLogger(__name__)

BACKBONES = {
    "mobilenetv2": (keras.applications.MobileNetV2, (2.0, -1.0)),
    "efficientnetb0": (keras.applications.EfficientNetB0, (255.0, 0.0)),
}


def build_single_backbone_model(
    name: str, data_cfg: DataConfig, model_cfg: ModelConfig
) -> keras.Model:
    """Same head as the hybrid model, but fed by one backbone only."""
    if name not in BACKBONES:
        raise ValueError(f"Unknown baseline {name!r}; choose from {sorted(BACKBONES)}")
    constructor, (scale, offset) = BACKBONES[name]

    backbone = constructor(
        input_shape=data_cfg.input_shape, include_top=False, weights=model_cfg.weights
    )
    backbone.trainable = False

    inputs = keras.Input(shape=data_cfg.input_shape, name="leaf_image")
    x = layers.Rescaling(scale, offset=offset, name=f"{name}_rescale")(inputs)
    x = layers.GlobalAveragePooling2D(name=f"{name}_gap")(backbone(x, training=False))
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

    model = build_single_backbone_model(name, data_cfg, config.model)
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
        "report": report,
    }


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    defaults = Config()
    parser = argparse.ArgumentParser(description="Train and score the single-backbone baselines.")
    parser.add_argument("--data-dir", type=Path, default=defaults.data.data_dir)
    parser.add_argument("--artifact-dir", type=Path, default=defaults.train.artifact_dir)
    parser.add_argument("--epochs", type=int, default=defaults.train.epochs_phase1)
    parser.add_argument(
        "--baselines", nargs="+", default=sorted(BACKBONES), choices=sorted(BACKBONES)
    )
    parser.add_argument(
        "--hybrid-model",
        type=Path,
        default=None,
        help="Optional trained hybrid .keras model to score alongside the baselines.",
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

    if args.hybrid_model:
        hybrid = keras.models.load_model(args.hybrid_model)
        hybrid_results = evaluate(
            hybrid, splits, config, artifact_dir=Path(args.artifact_dir) / "hybrid"
        )
        results["hybrid"] = {
            "accuracy": hybrid_results["test_accuracy"],
            "weighted_f1": hybrid_results["classification_report"]["weighted_avg"]["f1"],
        }

    destination = Path(args.artifact_dir) / "baseline_comparison.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps({k: {"accuracy": v["accuracy"]} for k, v in results.items()}, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
