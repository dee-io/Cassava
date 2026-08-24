"""Central configuration for the modified EfficientNetB3 classifier.

Every value here is traceable to the methodology in Chapter Three of
"A Mobile System for Cassava Disease Detection and Classification Using a
Modified EfficientNetB3 Deep Learning Model and Leaf Image Analysis"
(Zubair Yahya, 2026).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# --- Class taxonomy (Section 3.2) -------------------------------------------
# Index order matches the official Kaggle "Cassava Leaf Disease Classification"
# label_num_to_disease_map.json so that train.csv labels can be used directly.
CLASS_NAMES: tuple[str, ...] = ("CBB", "CBSD", "CGM", "CMD", "Healthy")

CLASS_LABELS: dict[str, str] = {
    "CBB": "Cassava Bacterial Blight",
    "CBSD": "Cassava Brown Streak Disease",
    "CGM": "Cassava Green Mite Damage",
    "CMD": "Cassava Mosaic Disease",
    "Healthy": "Healthy",
}

NUM_CLASSES = len(CLASS_NAMES)

# --- Paths ------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_ROOT = PROJECT_ROOT / "model"
DEFAULT_DATA_DIR = MODEL_ROOT / "data"
DEFAULT_ARTIFACT_DIR = MODEL_ROOT / "artifacts"


@dataclass(frozen=True)
class DataConfig:
    """Data acquisition, preprocessing and splitting (Sections 3.2 - 3.4)."""

    data_dir: Path = DEFAULT_DATA_DIR
    #: Kaggle competition layout: <data_dir>/train.csv + <data_dir>/train_images/.
    #: Folder layout: <data_dir>/<class_name>/*.jpg. Auto-detected by data.py.
    csv_name: str = "train.csv"
    images_dirname: str = "train_images"

    #: 3.3.1 - EfficientNetB3's native training resolution. Changing this alone is
    #: enough to retarget the whole system: the exporter writes it into
    #: labels.json, and the mobile app reads its input geometry from there.
    image_size: tuple[int, int] = (300, 300)
    channels: int = 3                          # RGB
    rescale: float = 1.0 / 255.0               # 3.3.2 - normalise [0, 255] -> [0, 1]

    train_split: float = 0.70                  # 3.4
    val_split: float = 0.15
    test_split: float = 0.15
    seed: int = 42

    #: Augmentation applied to the TRAINING SET ONLY (Section 3.3.3).
    rotation_range: int = 40                   # +/- 40 degrees
    horizontal_flip: bool = True
    vertical_flip: bool = True
    zoom_range: float = 0.2                    # up to 20%
    brightness_range: tuple[float, float] = (0.8, 1.2)
    contrast_range: tuple[float, float] = (0.8, 1.2)
    shear_range: float = 0.2

    shuffle_buffer: int = 2048
    prefetch: bool = True

    @property
    def input_shape(self) -> tuple[int, int, int]:
        return (*self.image_size, self.channels)


@dataclass(frozen=True)
class ModelConfig:
    """Modified EfficientNetB3 architecture (Section 3.5.1, Figure 3.2).

    "Modified" refers to three departures from the stock ImageNet network:
    its 1000-class top is removed and replaced with the regularised head
    configured below, the input is taken in [0, 1] rather than [0, 255], and
    only the upper fraction of the backbone is fine-tuned (Section 3.6).
    """

    #: Units in the intermediate dense layer. Set to 0 for a head that goes
    #: straight from pooling to the softmax classifier.
    dense_units: int = 512
    dropout_rate: float = 0.5     # Dropout(0.5) before the classifier
    #: Batch normalisation between pooling and the dense layer. Off by default;
    #: `inspect_model.py` reports whether a trained file has one.
    head_batch_norm: bool = False
    #: Fraction of the backbone's layers left trainable during phase 2.
    fine_tune_fraction: float = 0.30
    weights: str | None = "imagenet"


@dataclass(frozen=True)
class TrainConfig:
    """Training hyperparameters (Table 3.2, Figure 3.5)."""

    batch_size: int = 32
    epochs_phase1: int = 25       # frozen / feature-extraction phase
    epochs_phase2: int = 25       # fine-tuning phase (50 total, with early stopping)
    lr_phase1: float = 1e-3
    lr_phase2: float = 1e-5
    early_stopping_patience: int = 10
    reduce_lr_patience: int = 4
    reduce_lr_factor: float = 0.5
    use_class_weights: bool = True                # 3.3.3
    loss: str = "categorical_crossentropy"
    label_smoothing: float = 0.0
    artifact_dir: Path = DEFAULT_ARTIFACT_DIR
    mixed_precision: bool = False


@dataclass(frozen=True)
class ExportConfig:
    """TensorFlow Lite conversion (Section 3.8)."""

    quantize: bool = True                 # dynamic-range quantisation -> ~18 MB
    representative_samples: int = 200     # used only for full int8 export
    int8: bool = False
    tflite_name: str = "cassava_efficientnetb3.tflite"
    labels_name: str = "labels.json"
    #: Target latency on a mid-range Android device (Section 3.7).
    target_latency_ms: float = 500.0


@dataclass(frozen=True)
class Config:
    data: DataConfig = field(default_factory=DataConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    train: TrainConfig = field(default_factory=TrainConfig)
    export: ExportConfig = field(default_factory=ExportConfig)


DEFAULT_CONFIG = Config()
