"""Tests for the modified EfficientNetB3 architecture (Section 3.5.1, Figure 3.2)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cassavaguard.config import NUM_CLASSES, DataConfig, ModelConfig
from cassavaguard.model import (
    build_model,
    compile_model,
    get_backbone,
    unfreeze_for_fine_tuning,
)

# Random init keeps the tests offline and fast; the ImageNet weights are only
# needed for real training. A reduced input size keeps them quick - the layer
# structure under test does not depend on resolution.
MODEL_CFG = ModelConfig(weights=None)
DATA_CFG = DataConfig(image_size=(128, 128))


@pytest.fixture(scope="module")
def model():
    return build_model(DATA_CFG, MODEL_CFG)


def test_input_and_output_shape(model) -> None:
    assert tuple(model.input_shape[1:]) == (128, 128, 3)
    assert tuple(model.output_shape[1:]) == (NUM_CLASSES,)


def test_default_input_is_b3_native_resolution() -> None:
    # EfficientNetB3 was trained at 300 x 300; Section 3.3.1 keeps that.
    assert DataConfig().image_size == (300, 300)
    assert DataConfig().input_shape == (300, 300, 3)


def test_backbone_is_efficientnetb3(model) -> None:
    backbone = get_backbone(model)
    assert "efficientnet" in backbone.name.lower()
    # B3's final feature map is 1536 channels, unlike B0's 1280.
    assert backbone.output.shape[-1] == 1536


def test_pooling_produces_1536_dimensional_features(model) -> None:
    assert model.get_layer("global_pool").output.shape[-1] == 1536


def test_head_matches_specification(model) -> None:
    assert model.get_layer("dense_1").units == 512
    assert model.get_layer("dense_1").activation.__name__ == "relu"
    assert model.get_layer("dropout_1").rate == 0.5
    assert model.get_layer("predictions").activation.__name__ == "softmax"


def test_stock_imagenet_top_is_removed(model) -> None:
    # The replaced top is the whole point of "modified": 5 classes, not 1000.
    assert model.get_layer("predictions").units == NUM_CLASSES


def test_optional_batch_norm_head() -> None:
    without = build_model(DATA_CFG, ModelConfig(weights=None, head_batch_norm=False))
    with pytest.raises(ValueError):
        without.get_layer("head_batch_norm")

    with_bn = build_model(DATA_CFG, ModelConfig(weights=None, head_batch_norm=True))
    assert with_bn.get_layer("head_batch_norm") is not None


def test_head_without_dense_layer() -> None:
    """dense_units=0 gives a pooling-straight-to-softmax head."""
    minimal = build_model(DATA_CFG, ModelConfig(weights=None, dense_units=0))

    with pytest.raises(ValueError):
        minimal.get_layer("dense_1")
    assert tuple(minimal.output_shape[1:]) == (NUM_CLASSES,)


def test_backbone_is_frozen_in_phase_one(model) -> None:
    assert get_backbone(model).trainable is False


def test_fine_tuning_unfreezes_only_upper_layers() -> None:
    fresh = build_model(DATA_CFG, MODEL_CFG)
    before = len(fresh.trainable_weights)

    unfreeze_for_fine_tuning(fresh, MODEL_CFG)

    assert len(fresh.trainable_weights) > before
    trainable = [layer.trainable for layer in get_backbone(fresh).layers]
    assert any(trainable), "no layer was unfrozen"
    assert not all(trainable), "the whole backbone was unfrozen"
    assert not trainable[0], "the input-side layers should stay frozen"
    assert trainable[-1], "the top-side layers should train"


def test_batchnorm_stays_frozen_during_fine_tuning() -> None:
    from tensorflow.keras import layers

    fresh = build_model(DATA_CFG, MODEL_CFG)
    unfreeze_for_fine_tuning(fresh, MODEL_CFG)

    for layer in get_backbone(fresh).layers:
        if isinstance(layer, layers.BatchNormalization):
            assert layer.trainable is False


def test_forward_pass_returns_probability_distribution(model) -> None:
    batch = np.random.rand(2, 128, 128, 3).astype(np.float32)
    probabilities = model.predict(batch, verbose=0)

    assert probabilities.shape == (2, NUM_CLASSES)
    assert np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-5)
    assert (probabilities >= 0).all()


def test_compile_sets_adam_and_required_metrics(model) -> None:
    compile_model(model, 1e-3)
    assert model.optimizer.__class__.__name__ == "Adam"

    # Keras 3 only materialises the individual metric names once the compiled
    # metrics have seen a batch, so evaluate one before reading them back.
    images = np.random.rand(2, 128, 128, 3).astype(np.float32)
    labels = np.eye(NUM_CLASSES, dtype=np.float32)[[0, 1]]
    results = model.evaluate(images, labels, verbose=0, return_dict=True)

    assert {"accuracy", "precision", "recall", "auc"} <= set(results)


def test_model_trains_one_step() -> None:
    """A single gradient step must actually update the head weights."""
    fresh = build_model(DATA_CFG, MODEL_CFG)
    compile_model(fresh, 1e-3)

    images = np.random.rand(4, 128, 128, 3).astype(np.float32)
    labels = np.eye(NUM_CLASSES, dtype=np.float32)[[0, 1, 2, 3]]
    before = fresh.get_layer("dense_1").get_weights()[0].copy()

    fresh.fit(images, labels, epochs=1, batch_size=2, verbose=0)

    after = fresh.get_layer("dense_1").get_weights()[0]
    assert not np.allclose(before, after)
