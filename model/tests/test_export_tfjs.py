"""Guards on the browser export.

The failure this file exists to prevent: a model trained elsewhere - a different
resolution, a different number of classes - converting cleanly and then
misdiagnosing every leaf, because the web client reads the softmax positionally
and has no way to know the vector means something else.

These tests deliberately use stand-in models rather than building a real
EfficientNetB3: the validation logic is what is under test, and it should be
runnable without a GPU or a training environment.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from cassavaguard.config import CLASS_NAMES, DataConfig
from cassavaguard.export_tfjs import QUANTIZATION, validate


def fake_model(
    input_shape=(None, 300, 300, 3),
    classes: int = len(CLASS_NAMES),
    activation: str | None = "softmax",
    parameters: int = 12_000_000,
):
    last_layer = SimpleNamespace(
        activation=SimpleNamespace(__name__=activation) if activation else None
    )
    return SimpleNamespace(
        inputs=[SimpleNamespace(shape=input_shape)],
        outputs=[SimpleNamespace(shape=(None, classes))],
        layers=[last_layer],
        count_params=lambda: parameters,
    )


def test_accepts_a_model_matching_the_configuration():
    summary = validate(fake_model(), DataConfig())
    assert summary["classes"] == len(CLASS_NAMES)
    assert summary["input_shape"] == [None, 300, 300, 3]
    assert summary["final_activation"] == "softmax"
    assert summary["parameters"] == 12_000_000


def test_rejects_a_model_trained_at_another_resolution():
    with pytest.raises(ValueError, match="224"):
        validate(fake_model(input_shape=(None, 224, 224, 3)), DataConfig())


def test_rejects_a_greyscale_model():
    with pytest.raises(ValueError, match="configured for"):
        validate(fake_model(input_shape=(None, 300, 300, 1)), DataConfig())


def test_rejects_a_model_with_the_wrong_number_of_classes():
    with pytest.raises(ValueError, match="scores"):
        validate(fake_model(classes=1000), DataConfig())


def test_follows_a_reconfigured_input_resolution():
    config = DataConfig(image_size=(224, 224))
    summary = validate(fake_model(input_shape=(None, 224, 224, 3)), config)
    assert summary["input_shape"] == [None, 224, 224, 3]


def test_warns_but_allows_a_non_softmax_head(caplog):
    with caplog.at_level("WARNING"):
        summary = validate(fake_model(activation="sigmoid"), DataConfig())
    assert summary["final_activation"] == "sigmoid"
    assert "not softmax" in caplog.text


def test_quantisation_choices_are_the_ones_the_cli_offers():
    assert QUANTIZATION == ("float16", "uint8", "none")
