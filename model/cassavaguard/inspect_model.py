"""Report the architecture of a trained model file.

Use this to check what a `.keras`, `.h5` or `.tflite` file actually contains -
the backbone, the input resolution, and the classification head sitting on top -
so `ModelConfig` can be set to match weights that already exist.

    python -m cassavaguard.inspect_model --model artifacts/my_model.keras
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)

#: Layer types that form the classification head rather than the backbone.
HEAD_TYPES = {
    "GlobalAveragePooling2D",
    "GlobalMaxPooling2D",
    "Flatten",
    "BatchNormalization",
    "Dense",
    "Dropout",
    "Activation",
    "Rescaling",
}


def _describe_layer(layer: Any) -> dict[str, Any]:
    kind = type(layer).__name__
    detail: dict[str, Any] = {"name": layer.name, "type": kind}

    units = getattr(layer, "units", None)
    if units is not None:
        detail["units"] = int(units)

    activation = getattr(layer, "activation", None)
    if activation is not None and hasattr(activation, "__name__"):
        detail["activation"] = activation.__name__

    rate = getattr(layer, "rate", None)
    if rate is not None:
        detail["rate"] = float(rate)

    try:
        detail["output_shape"] = tuple(layer.output.shape)
    except (AttributeError, ValueError):
        pass

    return detail


def inspect_keras(model_path: Path) -> dict[str, Any]:
    """Describe a Keras model: input shape, backbone, and head layers."""
    from tensorflow import keras

    model = keras.models.load_model(model_path, compile=False)

    nested = [layer for layer in model.layers if isinstance(layer, keras.Model)]
    backbones = [
        {
            "name": sub.name,
            "layers": len(sub.layers),
            "parameters": int(sub.count_params()),
            "output_shape": tuple(sub.output.shape),
        }
        for sub in nested
    ]

    head = [
        _describe_layer(layer)
        for layer in model.layers
        if type(layer).__name__ in HEAD_TYPES
    ]

    return {
        "format": "keras",
        "name": model.name,
        "input_shape": tuple(model.input.shape),
        "output_shape": tuple(model.output.shape),
        "total_parameters": int(model.count_params()),
        "backbones": backbones,
        "head": head,
        "top_level_layers": [_describe_layer(layer) for layer in model.layers],
    }


def inspect_tflite(model_path: Path) -> dict[str, Any]:
    """Describe a TFLite flatbuffer: only the tensor signature is recoverable."""
    import tensorflow as tf

    interpreter = tf.lite.Interpreter(model_path=str(model_path))
    interpreter.allocate_tensors()

    def describe(detail: dict[str, Any]) -> dict[str, Any]:
        return {
            "name": detail["name"],
            "shape": [int(dimension) for dimension in detail["shape"]],
            "dtype": str(detail["dtype"].__name__),
        }

    return {
        "format": "tflite",
        "size_mb": round(model_path.stat().st_size / (1024 * 1024), 2),
        "inputs": [describe(detail) for detail in interpreter.get_input_details()],
        "outputs": [describe(detail) for detail in interpreter.get_output_details()],
        "note": "A TFLite file records tensor shapes, not layer structure. "
        "Inspect the .keras file to recover the head.",
    }


def summarise(report: dict[str, Any]) -> str:
    """Render the report as the settings that matter for ModelConfig."""
    lines: list[str] = []

    if report["format"] == "tflite":
        lines.append(f"TensorFlow Lite model ({report['size_mb']} MB)")
        for tensor in report["inputs"]:
            lines.append(f"  input  {tensor['name']}: {tensor['shape']} {tensor['dtype']}")
        for tensor in report["outputs"]:
            lines.append(f"  output {tensor['name']}: {tensor['shape']} {tensor['dtype']}")
        lines.append("")
        lines.append(report["note"])
        return "\n".join(lines)

    shape = report["input_shape"]
    lines.append(f"Keras model '{report['name']}'")
    lines.append(f"  input           : {tuple(shape)}")
    lines.append(f"  output          : {tuple(report['output_shape'])}")
    lines.append(f"  total parameters: {report['total_parameters']:,}")

    if report["backbones"]:
        lines.append("  backbone(s):")
        for backbone in report["backbones"]:
            lines.append(
                f"    {backbone['name']}: {backbone['layers']} layers, "
                f"{backbone['parameters']:,} params, output {backbone['output_shape']}"
            )
    else:
        lines.append("  backbone: not a nested sub-model (layers are inlined)")

    lines.append("  classification head, in order:")
    for layer in report["head"]:
        parts = [layer["type"]]
        if "units" in layer:
            parts.append(f"units={layer['units']}")
        if "activation" in layer:
            parts.append(f"activation={layer['activation']}")
        if "rate" in layer:
            parts.append(f"rate={layer['rate']}")
        lines.append(f"    {' '.join(parts)}")

    lines.append("")
    lines.append("Set these in cassavaguard/config.py:")
    if len(shape) >= 3:
        lines.append(f"  DataConfig.image_size = ({shape[1]}, {shape[2]})")

    dense = [layer for layer in report["head"] if layer["type"] == "Dense"]
    dropout = [layer for layer in report["head"] if layer["type"] == "Dropout"]
    has_bn = any(layer["type"] == "BatchNormalization" for layer in report["head"])

    if len(dense) > 1:
        lines.append(f"  ModelConfig.dense_units = {dense[0].get('units')}")
    else:
        lines.append("  ModelConfig.dense_units = 0   # no intermediate dense layer")
    if dropout:
        lines.append(f"  ModelConfig.dropout_rate = {dropout[0].get('rate')}")
    lines.append(f"  ModelConfig.head_batch_norm = {has_bn}")

    return "\n".join(lines)


def inspect(model_path: Path) -> dict[str, Any]:
    if model_path.suffix == ".tflite":
        return inspect_tflite(model_path)
    return inspect_keras(model_path)


def main(argv: list[str] | None = None) -> None:  # pragma: no cover - CLI
    logging.basicConfig(level=logging.WARNING)
    parser = argparse.ArgumentParser(description="Describe a trained model file.")
    parser.add_argument("--model", type=Path, required=True, help=".keras, .h5 or .tflite")
    parser.add_argument("--json", action="store_true", help="Emit the raw report as JSON.")
    args = parser.parse_args(argv)

    if not args.model.exists():
        raise SystemExit(f"No such file: {args.model}")

    report = inspect(args.model)
    print(json.dumps(report, indent=2, default=str) if args.json else summarise(report))


if __name__ == "__main__":  # pragma: no cover
    main()
