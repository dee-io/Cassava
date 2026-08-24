"""CassavaGuard - hybrid MobileNetV2 + EfficientNetB0 cassava disease classifier."""

from .config import CLASS_LABELS, CLASS_NAMES, NUM_CLASSES, Config, DEFAULT_CONFIG

__all__ = [
    "CLASS_LABELS",
    "CLASS_NAMES",
    "NUM_CLASSES",
    "Config",
    "DEFAULT_CONFIG",
    "__version__",
]

__version__ = "1.0.0"
