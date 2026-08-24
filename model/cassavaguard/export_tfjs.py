"""TensorFlow.js conversion for the browser client (Section 3.8).

The mobile app runs the model through TensorFlow Lite; the web app runs the same
weights through TensorFlow.js, inside the page, so a farmer gets the same
diagnosis from a browser as from the installed app and neither uploads the
photograph anywhere.

Produces the files the web client expects in ``web/public/model/``:

    model.json              graph topology + weight manifest
    group1-shard*of*.bin    the weights, in 4 MB shards
    labels.json             class order + human-readable names + input contract

    python -m cassavaguard.export_tfjs --model artifacts/cassava_efficientnetb3.keras

``labels.json`` is written by the same code as the TFLite export, so the three
halves of the system cannot drift: the app checks this file against its own
taxonomy at load time and refuses to run if the class order disagrees.
"""

from __future__ import annotations

import argparse
import json
import logging
import tempfile
from pathlib import Path
from typing import Any

from .config import CLASS_NAMES, Config, DataConfig

LOGGER = logging.getLogger(__name__)

#: Where the web client loads the model from.
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[2] / "web" / "public" / "model"

#: float16 halves the download with no measurable accuracy cost on this model,
#: and every browser that can run WebGL can read it. uint8 halves it again but
#: is quantised per-tensor, which does move predictions; "none" is the escape
#: hatch for checking that a conversion is faithful.
QUANTIZATION = ("float16", "uint8", "none")


def _require_tensorflowjs():
    try:
        import tensorflowjs as tfjs
    except ImportError as error:  # pragma: no cover - depends on the environment
        raise SystemExit(
            "The TensorFlow.js converter is not installed. Install it with:\n"
            "    pip install -r requirements-web.txt\n"
            "It is kept out of requirements.txt because training does not need it."
        ) from error
    return tfjs


def validate(model: Any, data_cfg: DataConfig) -> dict[str, Any]:
    """Check that a trained file really is the model this system deploys.

    The point of failure this guards against is a model trained elsewhere, at a
    different resolution or with a different number of classes, being converted
    happily and then misdiagnosing every leaf in the field. Everything here is
    checked before a single byte is written.
    """
    input_shape = tuple(model.inputs[0].shape)
    output_shape = tuple(model.outputs[0].shape)
    height, width = data_cfg.image_size

    if len(input_shape) != 4 or input_shape[1:] != (height, width, data_cfg.channels):
        raise ValueError(
            f"The model takes {input_shape[1:]} input, but this pipeline is configured "
            f"for {(height, width, data_cfg.channels)}. Either re-export from a model "
            "trained at that resolution, or set DataConfig.image_size to match and "
            "rebuild the web app so its labels.json agrees."
        )

    if len(output_shape) != 2 or output_shape[-1] != len(CLASS_NAMES):
        raise ValueError(
            f"The model produces {output_shape[-1]} scores, but the taxonomy has "
            f"{len(CLASS_NAMES)} classes {CLASS_NAMES}. The web client reads the "
            "softmax positionally, so a mismatch would shift every diagnosis."
        )

    activation = getattr(getattr(model.layers[-1], "activation", None), "__name__", None)
    if activation not in (None, "softmax"):
        LOGGER.warning(
            "The final layer activation is %s, not softmax. The app renormalises the "
            "output vector, so scores must be non-negative and comparable.",
            activation,
        )

    return {
        "input_shape": [int(dimension) if dimension is not None else None for dimension in input_shape],
        "classes": len(CLASS_NAMES),
        "parameters": int(model.count_params()),
        "final_activation": activation,
    }


def convert(
    model: Any,
    output_dir: Path,
    *,
    quantization: str = "float16",
    shard_size_bytes: int = 4 * 1024 * 1024,
) -> None:
    """Write a TensorFlow.js graph model for ``model`` into ``output_dir``.

    Keras 3 models have to go through a SavedModel: converting them directly
    hits the same tracing path that breaks the TFLite conversion. ``Model.export``
    exists only on Keras 3, so its absence is what selects the Keras 2 route.
    """
    tfjs = _require_tensorflowjs()
    quantization_map = None if quantization == "none" else {quantization: "*"}

    exporter = getattr(model, "export", None)
    if exporter is None:  # pragma: no cover - Keras 2 only
        LOGGER.info("Keras 2 detected: converting the model directly.")
        tfjs.converters.save_keras_model(
            model,
            str(output_dir),
            quantization_dtype_map=quantization_map,
            weight_shard_size_bytes=shard_size_bytes,
        )
        return

    with tempfile.TemporaryDirectory() as workspace:
        saved_model_dir = Path(workspace) / "saved_model"
        exporter(str(saved_model_dir))
        LOGGER.info("Exported SavedModel to %s for TensorFlow.js conversion", saved_model_dir)
        tfjs.converters.convert_tf_saved_model(
            str(saved_model_dir),
            str(output_dir),
            quantization_dtype_map=quantization_map,
            weight_shard_size_bytes=shard_size_bytes,
        )


def export(
    model_path: Path,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    config: Config | None = None,
    *,
    quantization: str = "float16",
) -> dict[str, Any]:
    """Convert a trained Keras model into the web client's model directory."""
    if quantization not in QUANTIZATION:
        raise ValueError(f"quantization must be one of {QUANTIZATION}, got {quantization!r}")

    from tensorflow import keras

    from .export_tflite import write_labels

    config = config or Config()
    model = keras.models.load_model(model_path)
    summary = validate(model, config.data)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # A re-export at a different quantisation leaves the old shards behind, and
    # a stale shard is a corrupt model rather than an old one.
    for stale in output_dir.glob("*.bin"):
        stale.unlink()

    convert(model, output_dir, quantization=quantization)
    labels_path = write_labels(output_dir / config.export.labels_name, config.data)

    shards = sorted(output_dir.glob("*.bin"))
    size_mb = sum(path.stat().st_size for path in shards) / (1024 * 1024)
    topology = output_dir / "model.json"
    if not topology.exists():  # pragma: no cover - converter contract
        raise RuntimeError(f"The converter wrote no model.json into {output_dir}.")

    summary.update(
        {
            "model_path": str(topology),
            "labels_path": str(labels_path),
            "shards": len(shards),
            "weights_mb": round(size_mb, 2),
            "quantization": quantization,
        }
    )
    LOGGER.info(
        "Exported %s (%d shards, %.2f MB of weights, %s)",
        topology,
        len(shards),
        size_mb,
        quantization,
    )
    return summary


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(
        description="Convert the trained model to TensorFlow.js for the web client.",
    )
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--quantization",
        choices=QUANTIZATION,
        default="float16",
        help="float16 (default) halves the download; uint8 halves it again but "
        "shifts predictions; none exports full float32.",
    )
    args = parser.parse_args(argv)

    summary = export(args.model, args.output_dir, quantization=args.quantization)
    print(json.dumps(summary, indent=2))
    print(
        "\nNext: cd web && npm run build   "
        "(the model is served from web/public/model/, so a dev server picks it up "
        "immediately and a build copies it into dist/)."
    )


if __name__ == "__main__":  # pragma: no cover
    main()
