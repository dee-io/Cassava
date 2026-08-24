"""Tests for the hybrid architecture (Section 3.5.1, Figure 3.1)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cassavaguard.config import NUM_CLASSES, DataConfig, ModelConfig
from cassavaguard.model import (
    build_hybrid_model,
    compile_model,
    get_backbones,
    unfreeze_for_fine_tuning,
)

# Random init keeps the tests offline and fast; the ImageNet weights are only
# needed for real training.
MODEL_CFG = ModelConfig(weights=None)


@pytest.fixture(scope="module")
def hybrid():
    return build_hybrid_model(DataConfig(), MODEL_CFG)


def test_input_and_output_shape(hybrid) -> None:
    assert tuple(hybrid.input_shape[1:]) == (224, 224, 3)
    assert tuple(hybrid.output_shape[1:]) == (NUM_CLASSES,)


def test_feature_fusion_is_2560_dimensional(hybrid) -> None:
    # Figure 3.1: 1280 (MobileNetV2) + 1280 (EfficientNetB0).
    fusion = hybrid.get_layer("feature_fusion")
    assert fusion.output.shape[-1] == 2560


def test_dense_head_matches_specification(hybrid) -> None:
    assert hybrid.get_layer("dense_1").units == 512
    assert hybrid.get_layer("dense_1").activation.__name__ == "relu"
    assert hybrid.get_layer("dropout_1").rate == 0.5
    assert hybrid.get_layer("predictions").activation.__name__ == "softmax"


def test_backbones_are_frozen_in_phase_one(hybrid) -> None:
    for backbone in get_backbones(hybrid):
        assert backbone.trainable is False


def test_fine_tuning_unfreezes_only_upper_layers() -> None:
    model = build_hybrid_model(DataConfig(), MODEL_CFG)
    before = len(model.trainable_weights)

    unfreeze_for_fine_tuning(model, MODEL_CFG)

    assert len(model.trainable_weights) > before
    for backbone in get_backbones(model):
        trainable = [layer.trainable for layer in backbone.layers]
        assert any(trainable), "no layer was unfrozen"
        assert not all(trainable), "the whole backbone was unfrozen"
        # Lower layers stay frozen; upper layers train.
        assert not trainable[0]
        assert trainable[-1]


def test_batchnorm_stays_frozen_during_fine_tuning() -> None:
    from tensorflow.keras import layers

    model = build_hybrid_model(DataConfig(), MODEL_CFG)
    unfreeze_for_fine_tuning(model, MODEL_CFG)

    for backbone in get_backbones(model):
        for layer in backbone.layers:
            if isinstance(layer, layers.BatchNormalization):
                assert layer.trainable is False


def test_forward_pass_returns_probability_distribution(hybrid) -> None:
    batch = np.random.rand(2, 224, 224, 3).astype(np.float32)
    probabilities = hybrid.predict(batch, verbose=0)

    assert probabilities.shape == (2, NUM_CLASSES)
    assert np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-5)
    assert (probabilities >= 0).all()


def test_compile_sets_adam_and_required_metrics(hybrid) -> None:
    compile_model(hybrid, 1e-3)
    assert hybrid.optimizer.__class__.__name__ == "Adam"

    # Keras 3 only materialises the individual metric names once the compiled
    # metrics have seen a batch, so evaluate one before reading them back.
    images = np.random.rand(2, 224, 224, 3).astype(np.float32)
    labels = np.eye(NUM_CLASSES, dtype=np.float32)[[0, 1]]
    results = hybrid.evaluate(images, labels, verbose=0, return_dict=True)

    assert {"accuracy", "precision", "recall", "auc"} <= set(results)


def test_model_trains_one_step() -> None:
    """A single gradient step must actually update the head weights."""
    model = build_hybrid_model(DataConfig(), MODEL_CFG)
    compile_model(model, 1e-3)

    images = np.random.rand(4, 224, 224, 3).astype(np.float32)
    labels = np.eye(NUM_CLASSES, dtype=np.float32)[[0, 1, 2, 3]]
    before = model.get_layer("dense_1").get_weights()[0].copy()

    model.fit(images, labels, epochs=1, batch_size=2, verbose=0)

    after = model.get_layer("dense_1").get_weights()[0]
    assert not np.allclose(before, after)
