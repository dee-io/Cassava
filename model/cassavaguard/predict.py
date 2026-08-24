"""Single-image inference against either the Keras or the TFLite model.

Used to sanity-check the exported model before it is bundled into the mobile
app, and to confirm that both give the same answer for the same leaf image.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import tensorflow as tf

from .config import CLASS_LABELS, CLASS_NAMES, DataConfig
from .data import decode_image

LOGGER = logging.getLogger(__name__)


def load_image(path: Path, data_cfg: DataConfig | None = None) -> np.ndarray:
    """Load one image with exactly the preprocessing of Sections 3.3.1 - 3.3.2."""
    data_cfg = data_cfg or DataConfig()
    image = decode_image(tf.constant(str(path)), data_cfg)
    return tf.expand_dims(image, 0).numpy().astype(np.float32)


def _config_for_input(
    height: int, width: int, data_cfg: DataConfig | None
) -> DataConfig:
    """Align the preprocessing resolution with what the model actually expects.

    Taking the size from the model rather than from the default config means a
    model trained at a different resolution is still fed correctly - otherwise
    the mismatch surfaces either as a shape error or, worse, as a silently
    wrong resize.
    """
    data_cfg = data_cfg or DataConfig()
    if data_cfg.image_size == (height, width):
        return data_cfg

    LOGGER.info(
        "Model expects %dx%d; overriding the configured %dx%d preprocessing size.",
        height,
        width,
        *data_cfg.image_size,
    )
    return replace(data_cfg, image_size=(height, width))


def _format(probabilities: np.ndarray) -> dict[str, Any]:
    ranked = np.argsort(-probabilities)
    top = int(ranked[0])
    return {
        "predicted_class": CLASS_NAMES[top],
        "predicted_label": CLASS_LABELS[CLASS_NAMES[top]],
        "confidence": float(probabilities[top]),
        "probabilities": {
            CLASS_NAMES[i]: float(probabilities[i]) for i in range(len(CLASS_NAMES))
        },
    }


def predict_keras(model_path: Path, image_path: Path, data_cfg: DataConfig | None = None):
    from tensorflow import keras

    model = keras.models.load_model(model_path)
    _, height, width, _ = model.input_shape
    batch = load_image(image_path, _config_for_input(height, width, data_cfg))
    return _format(np.asarray(model.predict(batch, verbose=0))[0])


def predict_tflite(model_path: Path, image_path: Path, data_cfg: DataConfig | None = None):
    interpreter = tf.lite.Interpreter(model_path=str(model_path))
    interpreter.allocate_tensors()
    input_detail = interpreter.get_input_details()[0]
    output_detail = interpreter.get_output_details()[0]

    _, height, width, _ = input_detail["shape"]
    batch = load_image(image_path, _config_for_input(int(height), int(width), data_cfg))
    interpreter.set_tensor(input_detail["index"], batch)
    interpreter.invoke()
    return _format(np.asarray(interpreter.get_tensor(output_detail["index"]))[0])


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Classify a single cassava leaf image.")
    parser.add_argument("image", type=Path)
    parser.add_argument("--model", type=Path, required=True, help=".keras or .tflite model")
    args = parser.parse_args(argv)

    predictor = predict_tflite if args.model.suffix == ".tflite" else predict_keras
    print(json.dumps(predictor(args.model, args.image), indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
