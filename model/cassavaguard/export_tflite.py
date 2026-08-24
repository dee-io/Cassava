"""TensorFlow Lite conversion for mobile deployment (Section 3.8).

Produces the two files the React Native app expects in ``mobile/assets/model/``:

    cassava_efficientnetb3.tflite   the quantised classifier
    labels.json             class order + human-readable names + input contract
"""

from __future__ import annotations

import argparse
import json
import logging
import tempfile
import time
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import tensorflow as tf
from tensorflow import keras

from .config import CLASS_LABELS, CLASS_NAMES, Config, DataConfig, ExportConfig
from .data import decode_image, index_dataset

LOGGER = logging.getLogger(__name__)


def _representative_dataset(
    data_cfg: DataConfig, samples: int
) -> Iterable[list[np.ndarray]]:
    """Yield real images so int8 quantisation can calibrate activation ranges."""
    paths, _ = index_dataset(data_cfg)
    rng = np.random.default_rng(data_cfg.seed)
    chosen = rng.choice(paths, size=min(samples, paths.size), replace=False)

    def generator():
        for path in chosen:
            image = decode_image(tf.constant(str(path)), data_cfg)
            yield [tf.expand_dims(image, 0).numpy().astype(np.float32)]

    return generator


def _make_converter(model: keras.Model, workspace: Path) -> tf.lite.TFLiteConverter:
    """Build a converter using whichever path the installed Keras supports.

    Keras 3 models must be exported to a SavedModel first:
    ``TFLiteConverter.from_keras_model`` traces them through a code path that
    aborts the process with ``LLVM ERROR: Failed to infer result type(s)``
    rather than raising. ``Model.export`` exists only on Keras 3, so its
    absence is what selects the legacy direct path for Keras 2.
    """
    exporter = getattr(model, "export", None)
    if exporter is None:
        return tf.lite.TFLiteConverter.from_keras_model(model)

    saved_model_dir = workspace / "saved_model"
    exporter(str(saved_model_dir))
    LOGGER.info("Exported SavedModel to %s for TFLite conversion", saved_model_dir)
    return tf.lite.TFLiteConverter.from_saved_model(str(saved_model_dir))


def convert(
    model: keras.Model,
    export_cfg: ExportConfig | None = None,
    data_cfg: DataConfig | None = None,
) -> bytes:
    """Convert a trained Keras model to a TFLite flatbuffer."""
    export_cfg = export_cfg or ExportConfig()
    with tempfile.TemporaryDirectory() as workspace:
        return _convert_with(model, export_cfg, data_cfg, Path(workspace))


def _convert_with(
    model: keras.Model,
    export_cfg: ExportConfig,
    data_cfg: DataConfig | None,
    workspace: Path,
) -> bytes:
    converter = _make_converter(model, workspace)

    if export_cfg.quantize:
        # Dynamic-range quantisation: weights to int8, activations kept float.
        # Roughly a 4x size reduction with negligible accuracy loss, and no
        # calibration data required.
        converter.optimizations = [tf.lite.Optimize.DEFAULT]

    if export_cfg.int8:
        if data_cfg is None:
            raise ValueError("Full int8 export needs a DataConfig for calibration images.")
        converter.representative_dataset = _representative_dataset(
            data_cfg, export_cfg.representative_samples
        )
        converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        converter.inference_input_type = tf.float32
        converter.inference_output_type = tf.float32

    return converter.convert()


def write_labels(destination: Path, data_cfg: DataConfig) -> Path:
    """Write the label manifest consumed by the mobile app."""
    payload: dict[str, Any] = {
        "classes": [
            {"index": index, "code": name, "label": CLASS_LABELS[name]}
            for index, name in enumerate(CLASS_NAMES)
        ],
        "input": {
            "width": data_cfg.image_size[1],
            "height": data_cfg.image_size[0],
            "channels": data_cfg.channels,
            "layout": "NHWC",
            "dtype": "float32",
            # The app must reproduce Section 3.3.2 exactly.
            "normalization": "pixel / 255.0",
        },
        "output": {"activation": "softmax", "size": len(CLASS_NAMES)},
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return destination


def benchmark_tflite(
    tflite_bytes: bytes, data_cfg: DataConfig, runs: int = 50, warmup: int = 5
) -> dict[str, float]:
    """Time single-image inference through the TFLite interpreter."""
    interpreter = tf.lite.Interpreter(model_content=tflite_bytes)
    interpreter.allocate_tensors()
    input_detail = interpreter.get_input_details()[0]
    output_detail = interpreter.get_output_details()[0]

    sample = np.random.rand(1, *data_cfg.input_shape).astype(np.float32)
    for _ in range(warmup):
        interpreter.set_tensor(input_detail["index"], sample)
        interpreter.invoke()

    timings: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        interpreter.set_tensor(input_detail["index"], sample)
        interpreter.invoke()
        interpreter.get_tensor(output_detail["index"])
        timings.append((time.perf_counter() - start) * 1000.0)

    array = np.asarray(timings)
    return {
        "mean_ms": float(array.mean()),
        "median_ms": float(np.median(array)),
        "p95_ms": float(np.percentile(array, 95)),
        "runs": runs,
    }


def export(
    model_path: Path,
    output_dir: Path,
    config: Config | None = None,
    *,
    benchmark: bool = False,
) -> dict[str, Any]:
    config = config or Config()
    model = keras.models.load_model(model_path)
    tflite_bytes = convert(model, config.export, config.data)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    tflite_path = output_dir / config.export.tflite_name
    tflite_path.write_bytes(tflite_bytes)
    labels_path = write_labels(output_dir / config.export.labels_name, config.data)

    size_mb = tflite_path.stat().st_size / (1024 * 1024)
    summary: dict[str, Any] = {
        "tflite_path": str(tflite_path),
        "labels_path": str(labels_path),
        "size_mb": round(size_mb, 2),
        "quantized": config.export.quantize,
        "int8": config.export.int8,
    }

    if benchmark:
        summary["latency_tflite_host"] = benchmark_tflite(tflite_bytes, config.data)

    LOGGER.info("Exported %s (%.2f MB)", tflite_path, size_mb)
    return summary


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    defaults = Config()
    parser = argparse.ArgumentParser(description="Convert the trained model to TFLite.")
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "mobile" / "assets" / "model",
    )
    parser.add_argument("--data-dir", type=Path, default=defaults.data.data_dir)
    parser.add_argument("--no-quantize", action="store_true")
    parser.add_argument(
        "--int8",
        action="store_true",
        help="Full integer quantisation (needs --data-dir for calibration images).",
    )
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args(argv)

    config = Config(
        data=DataConfig(data_dir=args.data_dir),
        export=ExportConfig(quantize=not args.no_quantize, int8=args.int8),
    )
    summary = export(args.model, args.output_dir, config, benchmark=args.benchmark)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
