"""End-to-end smoke test: train -> evaluate -> export TFLite -> predict.

Runs the real pipeline on a tiny synthetic dataset with a randomly initialised
backbone. It asserts nothing about accuracy - only that every stage of the
Chapter Three methodology executes and produces the artefacts the mobile app
consumes. Marked ``slow`` because it builds and converts the full backbone.

    pytest tests/test_pipeline_smoke.py -m slow
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cassavaguard.config import (
    CLASS_NAMES,
    NUM_CLASSES,
    Config,
    DataConfig,
    ExportConfig,
    ModelConfig,
    TrainConfig,
)

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def dataset_dir(tmp_path_factory) -> Path:
    from PIL import Image

    root = tmp_path_factory.mktemp("dataset")
    rng = np.random.default_rng(0)
    for class_index, class_name in enumerate(CLASS_NAMES):
        class_dir = root / class_name
        class_dir.mkdir()
        for i in range(8):
            # Give each class a distinct colour bias so the head has signal.
            array = rng.integers(0, 60, (48, 48, 3), dtype=np.uint8)
            array[:, :, class_index % 3] += 150
            Image.fromarray(array).save(class_dir / f"{i}.jpg")
    return root


@pytest.fixture(scope="module")
def trained(dataset_dir: Path, tmp_path_factory):
    from cassavaguard.train import train

    artifact_dir = tmp_path_factory.mktemp("artifacts")
    config = Config(
        # A reduced input keeps the run quick; the pipeline stages under test
        # are resolution-independent.
        data=DataConfig(data_dir=dataset_dir, image_size=(128, 128)),
        model=ModelConfig(weights=None),  # offline: no ImageNet download
        train=TrainConfig(
            batch_size=4,
            epochs_phase1=1,
            epochs_phase2=1,
            artifact_dir=artifact_dir,
        ),
        export=ExportConfig(quantize=True),
    )
    model, history = train(config)
    return model, history, config, artifact_dir


def test_training_writes_expected_artifacts(trained) -> None:
    _, history, _, artifact_dir = trained

    assert (artifact_dir / "cassava_efficientnetb3.keras").exists()
    assert (artifact_dir / "splits.json").exists()
    assert (artifact_dir / "class_weights.json").exists()

    # Both phases contributed epochs to the merged learning curve.
    assert len(history["loss"]) == 2
    assert history["phase1_epochs"] == [1]

    weights = json.loads((artifact_dir / "class_weights.json").read_text())
    assert set(weights) == set(CLASS_NAMES)


def test_evaluation_produces_metrics_and_figures(trained) -> None:
    from cassavaguard.data import load_split_manifest
    from cassavaguard.evaluate import evaluate, format_report

    model, history, config, artifact_dir = trained
    splits = load_split_manifest(artifact_dir / "splits.json")

    results = evaluate(
        model, splits, config, artifact_dir=artifact_dir, history=history
    )

    assert 0.0 <= results["test_accuracy"] <= 1.0
    assert np.array(results["confusion_matrix"]).shape == (NUM_CLASSES, NUM_CLASSES)
    assert np.array(results["confusion_matrix"]).sum() == len(splits.test)
    assert results["latency_host_keras"]["mean_ms"] > 0

    figures = artifact_dir / "figures"
    for name in (
        "fig4.1_learning_curves.png",
        "fig4.2_confusion_matrix.png",
        "fig4.4_roc_curves.png",
        "fig3.4_class_distribution.png",
    ):
        assert (figures / name).exists(), name

    assert "Table 4.1" in format_report(results)


def test_tflite_export_matches_keras_predictions(trained, tmp_path: Path) -> None:
    from cassavaguard.export_tflite import export
    from cassavaguard.predict import predict_keras, predict_tflite

    model, _, config, artifact_dir = trained
    summary = export(
        artifact_dir / "cassava_efficientnetb3.keras", tmp_path, config, benchmark=True
    )

    tflite_path = Path(summary["tflite_path"])
    labels_path = Path(summary["labels_path"])
    assert tflite_path.exists() and summary["size_mb"] > 0
    assert summary["latency_tflite_host"]["mean_ms"] > 0

    # The labels manifest is the app's contract with the model.
    labels = json.loads(labels_path.read_text())
    assert [entry["code"] for entry in labels["classes"]] == list(CLASS_NAMES)
    assert labels["input"]["width"] == 128 and labels["input"]["height"] == 128
    assert labels["input"]["normalization"] == "pixel / 255.0"

    # Both predictors derive their preprocessing size from the model itself,
    # so neither needs to be told the training resolution.
    image = next((config.data.data_dir / CLASS_NAMES[0]).glob("*.jpg"))
    keras_result = predict_keras(artifact_dir / "cassava_efficientnetb3.keras", image)
    tflite_result = predict_tflite(tflite_path, image)

    assert keras_result["predicted_class"] == tflite_result["predicted_class"]
    assert tflite_result["confidence"] == pytest.approx(
        keras_result["confidence"], abs=0.05
    )
    assert sum(tflite_result["probabilities"].values()) == pytest.approx(1.0, abs=1e-4)
