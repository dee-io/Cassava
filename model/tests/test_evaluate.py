"""Tests for the evaluation metrics of Section 3.7."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cassavaguard.config import CLASS_NAMES, NUM_CLASSES
from cassavaguard.evaluate import (
    auc_ovr,
    auc_score,
    classification_report,
    confusion_matrix,
    format_report,
    roc_curve_ovr,
)


def test_confusion_matrix_counts() -> None:
    y_true = np.array([0, 0, 1, 2, 3, 4])
    y_pred = np.array([0, 1, 1, 2, 3, 4])
    matrix = confusion_matrix(y_true, y_pred)

    assert matrix.shape == (NUM_CLASSES, NUM_CLASSES)
    assert matrix.sum() == y_true.size
    assert matrix[0, 0] == 1 and matrix[0, 1] == 1
    assert np.trace(matrix) == 5


def test_perfect_classification_scores_one() -> None:
    y_true = np.repeat(np.arange(NUM_CLASSES), 4)
    report = classification_report(y_true, y_true.copy())

    assert report["accuracy"] == pytest.approx(1.0)
    assert report["macro_avg"]["f1"] == pytest.approx(1.0)
    for name in CLASS_NAMES:
        assert report["per_class"][name]["precision"] == pytest.approx(1.0)
        assert report["per_class"][name]["support"] == 4


def test_precision_recall_f1_against_hand_worked_example() -> None:
    # Class 0: 3 true, predicted 4 times, 2 correct -> P=0.5, R=2/3.
    y_true = np.array([0, 0, 0, 1, 1])
    y_pred = np.array([0, 0, 1, 0, 0])
    report = classification_report(y_true, y_pred)

    class_zero = report["per_class"][CLASS_NAMES[0]]
    assert class_zero["precision"] == pytest.approx(2 / 4)
    assert class_zero["recall"] == pytest.approx(2 / 3)
    assert class_zero["f1"] == pytest.approx(2 * 0.5 * (2 / 3) / (0.5 + 2 / 3))
    assert report["accuracy"] == pytest.approx(2 / 5)


def test_absent_class_does_not_divide_by_zero() -> None:
    y_true = np.array([0, 0, 1, 1])
    report = classification_report(y_true, np.array([0, 0, 1, 1]))

    unused = report["per_class"][CLASS_NAMES[4]]
    assert unused["support"] == 0
    assert unused["precision"] == 0.0
    assert np.isfinite(report["macro_avg"]["f1"])


def test_weighted_average_favours_the_majority_class() -> None:
    # Majority class 3 perfect, minority class 0 always wrong.
    y_true = np.array([3] * 90 + [0] * 10)
    y_pred = np.array([3] * 90 + [3] * 10)
    report = classification_report(y_true, y_pred)

    assert report["weighted_avg"]["recall"] > report["macro_avg"]["recall"]
    assert report["accuracy"] == pytest.approx(0.9)


def test_auc_is_one_for_a_perfect_ranking() -> None:
    y_true = np.array([0, 0, 1, 1])
    binary = (y_true == 1).astype(np.int64)
    scores = np.array([0.1, 0.2, 0.8, 0.9])

    fpr, tpr = roc_curve_ovr(binary, scores)
    assert auc_score(fpr, tpr) == pytest.approx(1.0, abs=1e-6)


def test_auc_is_half_for_a_constant_score() -> None:
    binary = np.array([0, 1, 0, 1])
    fpr, tpr = roc_curve_ovr(binary, np.full(4, 0.5))
    assert auc_score(fpr, tpr) == pytest.approx(0.5, abs=1e-6)


def test_auc_ovr_covers_every_class_and_macro_average() -> None:
    rng = np.random.default_rng(0)
    y_true = np.repeat(np.arange(NUM_CLASSES), 20)
    probabilities = rng.random((y_true.size, NUM_CLASSES))
    # Nudge the true class up so the AUC is meaningfully above chance.
    probabilities[np.arange(y_true.size), y_true] += 1.5
    probabilities /= probabilities.sum(axis=1, keepdims=True)

    scores = auc_ovr(y_true, probabilities)
    assert set(CLASS_NAMES) < set(scores)
    assert 0.5 < scores["macro_avg"] <= 1.0


def test_format_report_renders_every_class() -> None:
    y_true = np.repeat(np.arange(NUM_CLASSES), 3)
    probabilities = np.eye(NUM_CLASSES)[y_true]
    results = {
        "class_names": list(CLASS_NAMES),
        "classification_report": classification_report(y_true, y_true.copy()),
        "auc_roc_ovr": auc_ovr(y_true, probabilities),
        "latency_host_keras": {"mean_ms": 123.4},
    }

    text = format_report(results)
    for name in CLASS_NAMES:
        assert name in text
    assert "Table 4.1" in text and "Table 4.2" in text
