"""Two-phase transfer-learning training loop (Section 3.6, Table 3.2, Figure 3.5).

Phase 1 - feature extraction : the EfficientNetB3 backbone frozen, LR = 1e-3.
Phase 2 - fine-tuning        : upper backbone layers unfrozen, LR = 1e-5.

Early stopping (patience 10, monitoring validation loss) and class weighting
are applied exactly as specified in Table 3.2.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

import tensorflow as tf
from tensorflow import keras

from .config import CLASS_NAMES, Config, DataConfig, ModelConfig, TrainConfig
from .data import (
    DatasetSplits,
    build_dataset,
    compute_class_weights,
    load_splits,
    save_split_manifest,
)
from .model import build_model, compile_model, unfreeze_for_fine_tuning

LOGGER = logging.getLogger(__name__)


def apply_class_weights(
    dataset: tf.data.Dataset, class_weights: dict[int, float]
) -> tf.data.Dataset:
    """Attach per-sample weights derived from the class weights.

    Keras applies ``sample_weight`` as a multiplier on each example's loss
    term, which is mathematically identical to passing ``class_weight`` to
    ``fit`` but works consistently across Keras 2 and Keras 3 with one-hot
    targets and ``tf.data`` inputs.
    """
    lookup = tf.constant(
        [class_weights.get(i, 1.0) for i in range(len(CLASS_NAMES))], dtype=tf.float32
    )

    def _attach(images: tf.Tensor, labels: tf.Tensor):
        weights = tf.gather(lookup, tf.argmax(labels, axis=-1))
        return images, labels, weights

    return dataset.map(_attach, num_parallel_calls=tf.data.AUTOTUNE)


def build_callbacks(
    cfg: TrainConfig, artifact_dir: Path, phase: str
) -> list[keras.callbacks.Callback]:
    checkpoint_path = artifact_dir / f"best_{phase}.keras"
    return [
        keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=cfg.early_stopping_patience,
            restore_best_weights=True,
            verbose=1,
        ),
        keras.callbacks.ModelCheckpoint(
            filepath=str(checkpoint_path),
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=cfg.reduce_lr_factor,
            patience=cfg.reduce_lr_patience,
            min_lr=1e-7,
            verbose=1,
        ),
        keras.callbacks.CSVLogger(str(artifact_dir / f"history_{phase}.csv")),
    ]


def _merge_history(
    phase1: dict[str, list[float]], phase2: dict[str, list[float]]
) -> dict[str, list[float]]:
    """Concatenate the two phases so learning curves plot as one run."""
    merged: dict[str, list[float]] = {}
    for key in set(phase1) | set(phase2):
        merged[key] = list(phase1.get(key, [])) + list(phase2.get(key, []))
    merged["phase1_epochs"] = [len(next(iter(phase1.values()), []))]
    return merged


def train(
    config: Config | None = None,
    splits: DatasetSplits | None = None,
) -> tuple[keras.Model, dict[str, Any]]:
    """Run both training phases and return the fitted model plus its history."""
    config = config or Config()
    data_cfg: DataConfig = config.data
    model_cfg: ModelConfig = config.model
    train_cfg: TrainConfig = config.train

    artifact_dir = Path(train_cfg.artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)

    if train_cfg.mixed_precision:
        keras.mixed_precision.set_global_policy("mixed_float16")

    splits = splits or load_splits(data_cfg)
    save_split_manifest(splits, artifact_dir / "splits.json")

    train_ds = build_dataset(
        splits.train, data_cfg, batch_size=train_cfg.batch_size, training=True
    )
    val_ds = build_dataset(
        splits.val, data_cfg, batch_size=train_cfg.batch_size, training=False
    )

    class_weights: dict[int, float] = {}
    if train_cfg.use_class_weights:
        class_weights = compute_class_weights(splits.train.labels)
        train_ds = apply_class_weights(train_ds, class_weights)

    model = build_model(data_cfg, model_cfg)

    # ---- Phase 1: frozen backbones -------------------------------------
    LOGGER.info("Phase 1 - feature extraction (LR=%s)", train_cfg.lr_phase1)
    compile_model(
        model,
        train_cfg.lr_phase1,
        loss=train_cfg.loss,
        label_smoothing=train_cfg.label_smoothing,
    )
    history1 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=train_cfg.epochs_phase1,
        callbacks=build_callbacks(train_cfg, artifact_dir, "phase1"),
        verbose=1,
    )

    # ---- Phase 2: fine-tuning ------------------------------------------
    LOGGER.info("Phase 2 - fine-tuning (LR=%s)", train_cfg.lr_phase2)
    unfreeze_for_fine_tuning(model, model_cfg)
    # Re-compiling is required for the new trainable flags to take effect.
    compile_model(
        model,
        train_cfg.lr_phase2,
        loss=train_cfg.loss,
        label_smoothing=train_cfg.label_smoothing,
    )
    history2 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=train_cfg.epochs_phase2,
        callbacks=build_callbacks(train_cfg, artifact_dir, "phase2"),
        verbose=1,
    )

    model_path = artifact_dir / "cassava_efficientnetb3.keras"
    model.save(model_path)
    LOGGER.info("Saved trained model to %s", model_path)

    history = _merge_history(history1.history, history2.history)
    (artifact_dir / "history.json").write_text(
        json.dumps(history, indent=2), encoding="utf-8"
    )
    (artifact_dir / "class_weights.json").write_text(
        json.dumps({CLASS_NAMES[i]: w for i, w in class_weights.items()}, indent=2),
        encoding="utf-8",
    )
    return model, history


def build_arg_parser() -> argparse.ArgumentParser:
    defaults = Config()
    parser = argparse.ArgumentParser(
        description="Train the modified EfficientNetB3 cassava classifier."
    )
    parser.add_argument("--data-dir", type=Path, default=defaults.data.data_dir)
    parser.add_argument("--artifact-dir", type=Path, default=defaults.train.artifact_dir)
    parser.add_argument("--batch-size", type=int, default=defaults.train.batch_size)
    parser.add_argument("--epochs-phase1", type=int, default=defaults.train.epochs_phase1)
    parser.add_argument("--epochs-phase2", type=int, default=defaults.train.epochs_phase2)
    parser.add_argument("--lr-phase1", type=float, default=defaults.train.lr_phase1)
    parser.add_argument("--lr-phase2", type=float, default=defaults.train.lr_phase2)
    parser.add_argument("--seed", type=int, default=defaults.data.seed)
    parser.add_argument(
        "--no-class-weights",
        action="store_true",
        help="Disable the class weighting of Section 3.3.3.",
    )
    parser.add_argument(
        "--mixed-precision",
        action="store_true",
        help="Enable mixed-float16 training (recommended on the Colab T4 GPU).",
    )
    return parser


def config_from_args(args: argparse.Namespace) -> Config:
    defaults = Config()
    return Config(
        data=DataConfig(data_dir=args.data_dir, seed=args.seed),
        model=defaults.model,
        train=TrainConfig(
            batch_size=args.batch_size,
            epochs_phase1=args.epochs_phase1,
            epochs_phase2=args.epochs_phase2,
            lr_phase1=args.lr_phase1,
            lr_phase2=args.lr_phase2,
            use_class_weights=not args.no_class_weights,
            artifact_dir=args.artifact_dir,
            mixed_precision=args.mixed_precision,
        ),
        export=defaults.export,
    )


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = build_arg_parser().parse_args(argv)
    train(config_from_args(args))


if __name__ == "__main__":  # pragma: no cover
    main()
