"""Model evaluation and reporting (Section 3.7; produces Figures 4.1 - 4.4).

Computes accuracy, per-class precision / recall / F1, macro AUC-ROC via the
one-vs-rest strategy, the confusion matrix, the learning curves, and the
single-image inference latency used to check the 500 ms target of Section 3.7.
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path
from typing import Any

import numpy as np
import tensorflow as tf
from tensorflow import keras

from .config import CLASS_LABELS, CLASS_NAMES, NUM_CLASSES, Config, DataConfig
from .data import DatasetSplits, Split, build_dataset, load_split_manifest, load_splits

LOGGER = logging.getLogger(__name__)


# --------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------
def confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray) -> np.ndarray:
    matrix = np.zeros((NUM_CLASSES, NUM_CLASSES), dtype=np.int64)
    for true_label, predicted_label in zip(y_true, y_pred):
        matrix[int(true_label), int(predicted_label)] += 1
    return matrix


def classification_report(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    """Per-class precision / recall / F1 plus macro and weighted averages."""
    matrix = confusion_matrix(y_true, y_pred)
    support = matrix.sum(axis=1)
    predicted = matrix.sum(axis=0)
    true_positives = np.diag(matrix)

    with np.errstate(divide="ignore", invalid="ignore"):
        precision = np.where(predicted > 0, true_positives / np.maximum(predicted, 1), 0.0)
        recall = np.where(support > 0, true_positives / np.maximum(support, 1), 0.0)
        denominator = precision + recall
        f1 = np.where(denominator > 0, 2 * precision * recall / np.maximum(denominator, 1e-12), 0.0)

    total = support.sum()
    report: dict[str, Any] = {
        "per_class": {
            CLASS_NAMES[i]: {
                "label": CLASS_LABELS[CLASS_NAMES[i]],
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
            }
            for i in range(NUM_CLASSES)
        },
        "accuracy": float(true_positives.sum() / total) if total else 0.0,
        "macro_avg": {
            "precision": float(precision.mean()),
            "recall": float(recall.mean()),
            "f1": float(f1.mean()),
        },
        "weighted_avg": {
            "precision": float(np.average(precision, weights=support)) if total else 0.0,
            "recall": float(np.average(recall, weights=support)) if total else 0.0,
            "f1": float(np.average(f1, weights=support)) if total else 0.0,
        },
        "support": int(total),
    }
    return report


def roc_curve_ovr(y_true_binary: np.ndarray, scores: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """False-positive and true-positive rates for one class, one-vs-rest.

    Samples sharing a score sit at the same decision threshold, so they must be
    collapsed into a single ROC vertex. Emitting one vertex per sample instead
    would let the arbitrary tie order decide the curve - a model that assigns
    every sample an identical score would score anything but the 0.5 that
    chance-level performance demands.
    """
    order = np.argsort(-scores, kind="mergesort")
    y_sorted = y_true_binary[order]
    scores_sorted = scores[order]

    # One vertex per distinct score, always including the final sample.
    boundaries = np.flatnonzero(np.diff(scores_sorted))
    vertices = np.concatenate([boundaries, [y_sorted.size - 1]])

    true_positives = np.cumsum(y_sorted)[vertices]
    false_positives = (vertices + 1) - true_positives

    positives = max(int(y_true_binary.sum()), 1)
    negatives = max(int((1 - y_true_binary).sum()), 1)

    tpr = np.concatenate([[0.0], true_positives / positives])
    fpr = np.concatenate([[0.0], false_positives / negatives])
    return fpr, tpr


def auc_score(fpr: np.ndarray, tpr: np.ndarray) -> float:
    return float(np.trapezoid(tpr, fpr)) if hasattr(np, "trapezoid") else float(np.trapz(tpr, fpr))


def auc_ovr(y_true: np.ndarray, probabilities: np.ndarray) -> dict[str, float]:
    """One-vs-rest AUC-ROC per class plus the macro average (Section 3.7)."""
    scores: dict[str, float] = {}
    for index, name in enumerate(CLASS_NAMES):
        binary = (y_true == index).astype(np.int64)
        if binary.sum() == 0 or binary.sum() == binary.size:
            scores[name] = float("nan")
            continue
        fpr, tpr = roc_curve_ovr(binary, probabilities[:, index])
        scores[name] = auc_score(fpr, tpr)
    finite = [value for value in scores.values() if np.isfinite(value)]
    scores["macro_avg"] = float(np.mean(finite)) if finite else float("nan")
    return scores


# --------------------------------------------------------------------------
# Prediction + latency
# --------------------------------------------------------------------------
def predict_split(
    model: keras.Model, split: Split, data_cfg: DataConfig, batch_size: int = 32
) -> tuple[np.ndarray, np.ndarray]:
    """Return (true labels, predicted probabilities) for a split."""
    dataset = build_dataset(split, data_cfg, batch_size=batch_size, training=False)
    probabilities = model.predict(dataset, verbose=0)
    return split.labels.astype(np.int64), np.asarray(probabilities)


def measure_latency(
    model: keras.Model, data_cfg: DataConfig, runs: int = 50, warmup: int = 5
) -> dict[str, float]:
    """Single-image inference latency in milliseconds.

    This measures the Keras graph on the host machine. It is an upper-bound
    proxy only - the figure reported in Chapter Four must come from the
    quantised TFLite model running on an actual Android handset (see
    ``export_tflite.py --benchmark`` and the timing surfaced by the mobile app).
    """
    sample = tf.random.uniform((1, *data_cfg.input_shape), dtype=tf.float32)
    predict = tf.function(lambda x: model(x, training=False))
    for _ in range(warmup):
        predict(sample)

    timings: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        predict(sample)
        timings.append((time.perf_counter() - start) * 1000.0)

    array = np.asarray(timings)
    return {
        "mean_ms": float(array.mean()),
        "median_ms": float(np.median(array)),
        "p95_ms": float(np.percentile(array, 95)),
        "runs": runs,
    }


# --------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------
def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def plot_learning_curves(history: dict[str, list[float]], destination: Path) -> Path:
    """Figure 4.1 - training and validation accuracy / loss against epochs."""
    plt = _matplotlib()
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    epochs = range(1, len(history.get("loss", [])) + 1)

    axes[0].plot(epochs, history.get("accuracy", []), label="Training accuracy")
    axes[0].plot(epochs, history.get("val_accuracy", []), label="Validation accuracy")
    axes[0].set_title("Accuracy")
    axes[1].plot(epochs, history.get("loss", []), label="Training loss")
    axes[1].plot(epochs, history.get("val_loss", []), label="Validation loss")
    axes[1].set_title("Loss")

    phase1 = history.get("phase1_epochs", [0])
    boundary = phase1[0] if phase1 else 0
    for axis in axes:
        axis.set_xlabel("Epoch")
        if boundary:
            axis.axvline(boundary + 0.5, color="grey", linestyle="--", linewidth=1)
            axis.text(
                boundary + 0.7,
                axis.get_ylim()[1] * 0.95,
                "fine-tuning",
                fontsize=8,
                color="grey",
            )
        axis.legend()
        axis.grid(alpha=0.3)

    figure.suptitle("Figure 4.1: Training and validation accuracy and loss")
    figure.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=150)
    plt.close(figure)
    return destination


def plot_confusion_matrix(matrix: np.ndarray, destination: Path) -> Path:
    """Figure 4.2 - confusion matrix across the five classes."""
    plt = _matplotlib()
    normalised = matrix / np.maximum(matrix.sum(axis=1, keepdims=True), 1)
    figure, axis = plt.subplots(figsize=(6.5, 5.5))
    image = axis.imshow(normalised, cmap="Greens", vmin=0, vmax=1)

    axis.set_xticks(range(NUM_CLASSES), CLASS_NAMES, rotation=45, ha="right")
    axis.set_yticks(range(NUM_CLASSES), CLASS_NAMES)
    axis.set_xlabel("Predicted class")
    axis.set_ylabel("True class")
    axis.set_title("Figure 4.2: Confusion matrix on the test set")

    for row in range(NUM_CLASSES):
        for column in range(NUM_CLASSES):
            axis.text(
                column,
                row,
                f"{matrix[row, column]}\n{normalised[row, column]:.1%}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if normalised[row, column] > 0.5 else "black",
            )

    figure.colorbar(image, ax=axis, label="Proportion of true class")
    figure.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=150)
    plt.close(figure)
    return destination


def plot_roc_curves(y_true: np.ndarray, probabilities: np.ndarray, destination: Path) -> Path:
    """Figure 4.4 - one-vs-rest ROC curves for the five classes."""
    plt = _matplotlib()
    figure, axis = plt.subplots(figsize=(6.5, 5.5))
    for index, name in enumerate(CLASS_NAMES):
        binary = (y_true == index).astype(np.int64)
        if binary.sum() == 0:
            continue
        fpr, tpr = roc_curve_ovr(binary, probabilities[:, index])
        axis.plot(fpr, tpr, label=f"{name} (AUC = {auc_score(fpr, tpr):.3f})")

    axis.plot([0, 1], [0, 1], "k--", linewidth=1, label="Chance")
    axis.set_xlabel("False positive rate")
    axis.set_ylabel("True positive rate")
    axis.set_title("Figure 4.4: AUC-ROC curves (one-vs-rest)")
    axis.legend(loc="lower right", fontsize=8)
    axis.grid(alpha=0.3)
    figure.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=150)
    plt.close(figure)
    return destination


def plot_class_distribution(splits: DatasetSplits, destination: Path) -> Path:
    """Figure 3.4 - class distribution of the dataset."""
    plt = _matplotlib()
    counts = [
        splits.train.distribution[name]
        + splits.val.distribution[name]
        + splits.test.distribution[name]
        for name in CLASS_NAMES
    ]
    figure, axis = plt.subplots(figsize=(7, 4.5))
    bars = axis.bar(CLASS_NAMES, counts, color="#1f6f4a")
    axis.bar_label(bars, fmt="%d", fontsize=9)
    axis.set_ylabel("Number of images")
    axis.set_title("Figure 3.4: Class distribution of the dataset")
    axis.grid(axis="y", alpha=0.3)
    figure.tight_layout()
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=150)
    plt.close(figure)
    return destination


# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------
def evaluate(
    model: keras.Model,
    splits: DatasetSplits,
    config: Config,
    *,
    artifact_dir: Path,
    history: dict[str, list[float]] | None = None,
) -> dict[str, Any]:
    """Run the full Section 3.7 evaluation suite and write every artefact."""
    artifact_dir = Path(artifact_dir)
    figures_dir = artifact_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)

    y_true, probabilities = predict_split(
        model, splits.test, config.data, batch_size=config.train.batch_size
    )
    y_pred = probabilities.argmax(axis=1)

    report = classification_report(y_true, y_pred)
    matrix = confusion_matrix(y_true, y_pred)
    auc = auc_ovr(y_true, probabilities)
    latency = measure_latency(model, config.data)

    results: dict[str, Any] = {
        "test_accuracy": report["accuracy"],
        "classification_report": report,
        "confusion_matrix": matrix.tolist(),
        "auc_roc_ovr": auc,
        "latency_host_keras": latency,
        "latency_target_ms": config.export.target_latency_ms,
        "class_names": list(CLASS_NAMES),
    }

    plot_confusion_matrix(matrix, figures_dir / "fig4.2_confusion_matrix.png")
    plot_roc_curves(y_true, probabilities, figures_dir / "fig4.4_roc_curves.png")
    plot_class_distribution(splits, figures_dir / "fig3.4_class_distribution.png")
    if history:
        plot_learning_curves(history, figures_dir / "fig4.1_learning_curves.png")

    (artifact_dir / "evaluation.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
    LOGGER.info("Test accuracy: %.4f", report["accuracy"])
    LOGGER.info("Macro AUC-ROC: %.4f", auc["macro_avg"])
    return results


def format_report(results: dict[str, Any]) -> str:
    """Render Table 4.1 / 4.2 as plain text for the console and the write-up."""
    report = results["classification_report"]
    lines = [
        "Table 4.1: Class-wise classification performance on the test set",
        f"{'Class':<10}{'Precision':>11}{'Recall':>9}{'F1-Score':>10}{'Support':>9}",
    ]
    for name in results["class_names"]:
        row = report["per_class"][name]
        lines.append(
            f"{name:<10}{row['precision']:>11.3f}{row['recall']:>9.3f}"
            f"{row['f1']:>10.3f}{row['support']:>9d}"
        )
    weighted = report["weighted_avg"]
    lines.append(
        f"{'Weighted':<10}{weighted['precision']:>11.3f}{weighted['recall']:>9.3f}"
        f"{weighted['f1']:>10.3f}{report['support']:>9d}"
    )
    lines += [
        "",
        "Table 4.2: Overall performance",
        f"  Overall test accuracy   : {report['accuracy'] * 100:.2f}%",
        f"  Precision (weighted)    : {weighted['precision']:.3f}",
        f"  Recall (weighted)       : {weighted['recall']:.3f}",
        f"  F1-Score (weighted)     : {weighted['f1']:.3f}",
        f"  AUC-ROC (macro average) : {results['auc_roc_ovr']['macro_avg']:.3f}",
        f"  Host latency (mean)     : {results['latency_host_keras']['mean_ms']:.1f} ms",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Evaluate a trained CassavaGuard model.")
    defaults = Config()
    parser.add_argument("--model", type=Path, required=True, help="Path to the .keras model.")
    parser.add_argument("--data-dir", type=Path, default=defaults.data.data_dir)
    parser.add_argument("--artifact-dir", type=Path, default=defaults.train.artifact_dir)
    parser.add_argument(
        "--splits",
        type=Path,
        default=None,
        help="splits.json written by train.py; regenerated from --data-dir if omitted.",
    )
    args = parser.parse_args(argv)

    config = Config(data=DataConfig(data_dir=args.data_dir))
    splits = load_split_manifest(args.splits) if args.splits else load_splits(config.data)
    model = keras.models.load_model(args.model)

    history_path = Path(args.artifact_dir) / "history.json"
    history = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else None

    results = evaluate(model, splits, config, artifact_dir=args.artifact_dir, history=history)
    print(format_report(results))


if __name__ == "__main__":  # pragma: no cover
    main()
