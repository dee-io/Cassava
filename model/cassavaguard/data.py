"""Dataset discovery, stratified splitting and the tf.data input pipeline.

Implements Sections 3.2 (acquisition), 3.3 (preprocessing / augmentation /
class-imbalance handling) and 3.4 (70 / 15 / 15 splitting) of the methodology.

Two on-disk layouts are supported and auto-detected:

1. **Kaggle competition layout** (the dataset named in Section 3.2)::

       data/
         train.csv            # image_id,label   (label in 0..4)
         train_images/*.jpg

2. **Folder-per-class layout**::

       data/
         CBB/*.jpg  CBSD/*.jpg  CGM/*.jpg  CMD/*.jpg  Healthy/*.jpg
"""

from __future__ import annotations

import csv
import json
import logging
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import tensorflow as tf

from .config import CLASS_NAMES, NUM_CLASSES, DataConfig

LOGGER = logging.getLogger(__name__)

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp"}
AUTOTUNE = tf.data.AUTOTUNE


@dataclass(frozen=True)
class Split:
    """A single data subset: parallel arrays of file paths and integer labels."""

    paths: np.ndarray
    labels: np.ndarray

    def __len__(self) -> int:  # pragma: no cover - trivial
        return int(self.paths.shape[0])

    @property
    def distribution(self) -> dict[str, int]:
        counts = Counter(int(label) for label in self.labels)
        return {CLASS_NAMES[i]: counts.get(i, 0) for i in range(NUM_CLASSES)}


@dataclass(frozen=True)
class DatasetSplits:
    train: Split
    val: Split
    test: Split

    def summary(self) -> str:
        rows = [f"{'subset':<8}{'images':>8}  distribution"]
        for name in ("train", "val", "test"):
            split: Split = getattr(self, name)
            rows.append(f"{name:<8}{len(split):>8}  {split.distribution}")
        return "\n".join(rows)


# --------------------------------------------------------------------------
# Discovery
# --------------------------------------------------------------------------
def _index_from_csv(data_dir: Path, cfg: DataConfig) -> tuple[list[str], list[int]]:
    csv_path = data_dir / cfg.csv_name
    images_dir = data_dir / cfg.images_dirname
    paths: list[str] = []
    labels: list[int] = []
    missing = 0

    with csv_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            image_path = images_dir / row["image_id"]
            if not image_path.exists():
                missing += 1
                continue
            paths.append(str(image_path))
            labels.append(int(row["label"]))

    if missing:
        LOGGER.warning("%d rows in %s reference missing image files", missing, csv_path)
    return paths, labels


def _index_from_folders(data_dir: Path) -> tuple[list[str], list[int]]:
    paths: list[str] = []
    labels: list[int] = []
    for index, class_name in enumerate(CLASS_NAMES):
        class_dir = data_dir / class_name
        if not class_dir.is_dir():
            LOGGER.warning("No directory for class %s in %s", class_name, data_dir)
            continue
        for image_path in sorted(class_dir.iterdir()):
            if image_path.suffix.lower() in IMAGE_SUFFIXES:
                paths.append(str(image_path))
                labels.append(index)
    return paths, labels


def index_dataset(cfg: DataConfig) -> tuple[np.ndarray, np.ndarray]:
    """Return every (path, label) pair on disk, before any splitting."""
    data_dir = Path(cfg.data_dir)
    if not data_dir.is_dir():
        raise FileNotFoundError(
            f"Dataset directory {data_dir} does not exist. Download the Cassava Leaf "
            "Disease Classification dataset from Kaggle into this directory first "
            "(see model/README.md)."
        )

    if (data_dir / cfg.csv_name).is_file():
        paths, labels = _index_from_csv(data_dir, cfg)
    else:
        paths, labels = _index_from_folders(data_dir)

    if not paths:
        raise FileNotFoundError(f"No labelled images found under {data_dir}")

    bad = [label for label in labels if not 0 <= label < NUM_CLASSES]
    if bad:
        raise ValueError(f"Found {len(bad)} labels outside the range 0..{NUM_CLASSES - 1}")

    LOGGER.info("Indexed %d images across %d classes", len(paths), NUM_CLASSES)
    return np.asarray(paths), np.asarray(labels, dtype=np.int32)


# --------------------------------------------------------------------------
# Splitting (Section 3.4)
# --------------------------------------------------------------------------
def stratified_split(
    paths: np.ndarray, labels: np.ndarray, cfg: DataConfig
) -> DatasetSplits:
    """Split 70 / 15 / 15, stratified by class, on the *unaugmented* dataset.

    Stratification keeps the heavily over-represented CMD class proportionally
    present in every subset, so validation and test accuracy remain comparable
    to the real field distribution described in Section 3.2.
    """
    total = cfg.train_split + cfg.val_split + cfg.test_split
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"Split proportions must sum to 1.0, got {total}")

    rng = np.random.default_rng(cfg.seed)
    train_idx: list[np.ndarray] = []
    val_idx: list[np.ndarray] = []
    test_idx: list[np.ndarray] = []

    for class_index in range(NUM_CLASSES):
        member_idx = np.flatnonzero(labels == class_index)
        rng.shuffle(member_idx)
        count = member_idx.size
        n_train = int(round(count * cfg.train_split))
        n_val = int(round(count * cfg.val_split))
        # Any rounding remainder falls to the test set.
        n_val = min(n_val, max(count - n_train, 0))
        train_idx.append(member_idx[:n_train])
        val_idx.append(member_idx[n_train : n_train + n_val])
        test_idx.append(member_idx[n_train + n_val :])

    def build(chunks: list[np.ndarray]) -> Split:
        idx = np.concatenate(chunks) if chunks else np.array([], dtype=int)
        rng.shuffle(idx)
        return Split(paths=paths[idx], labels=labels[idx])

    splits = DatasetSplits(train=build(train_idx), val=build(val_idx), test=build(test_idx))
    LOGGER.info("Data split\n%s", splits.summary())
    return splits


# --------------------------------------------------------------------------
# Class imbalance (Section 3.3.3)
# --------------------------------------------------------------------------
def compute_class_weights(labels: np.ndarray) -> dict[int, float]:
    """Weights inversely proportional to class frequency in the training set.

    Uses the balanced heuristic ``n_samples / (n_classes * count_c)`` so the
    weights average to 1.0 and the loss scale stays comparable to unweighted
    training.
    """
    counts = np.bincount(labels, minlength=NUM_CLASSES).astype(np.float64)
    total = counts.sum()
    weights: dict[int, float] = {}
    for class_index, count in enumerate(counts):
        weights[class_index] = float(total / (NUM_CLASSES * count)) if count else 0.0
    LOGGER.info(
        "Class weights: %s",
        {CLASS_NAMES[i]: round(w, 3) for i, w in weights.items()},
    )
    return weights


# --------------------------------------------------------------------------
# Preprocessing + augmentation
# --------------------------------------------------------------------------
def decode_image(path: tf.Tensor, cfg: DataConfig) -> tf.Tensor:
    """Read, decode, resize to 224x224 (3.3.1) and rescale to [0, 1] (3.3.2)."""
    raw = tf.io.read_file(path)
    image = tf.io.decode_image(raw, channels=cfg.channels, expand_animations=False)
    image = tf.image.resize(image, cfg.image_size, method="bilinear")
    image = tf.cast(image, tf.float32) * cfg.rescale
    image.set_shape(cfg.input_shape)
    return image


def _random_shear(image: tf.Tensor, intensity: float) -> tf.Tensor:
    """Shear along the x-axis using a projective transform."""
    shear = tf.random.uniform([], -intensity, intensity)
    height = tf.cast(tf.shape(image)[0], tf.float32)
    # Offset keeps the sheared image centred rather than sliding out of frame.
    transform = tf.stack(
        [1.0, shear, -shear * height / 2.0, 0.0, 1.0, 0.0, 0.0, 0.0]
    )
    sheared = tf.raw_ops.ImageProjectiveTransformV3(
        images=tf.expand_dims(image, 0),
        transforms=tf.expand_dims(transform, 0),
        output_shape=tf.shape(image)[:2],
        fill_value=0.0,
        interpolation="BILINEAR",
        fill_mode="REFLECT",
    )
    return tf.squeeze(sheared, 0)


def augment(image: tf.Tensor, cfg: DataConfig) -> tf.Tensor:
    """Augmentation pipeline of Section 3.3.3 - training set only."""
    if cfg.horizontal_flip:
        image = tf.image.random_flip_left_right(image)
    if cfg.vertical_flip:
        image = tf.image.random_flip_up_down(image)

    # Random rotation up to +/- rotation_range degrees.
    if cfg.rotation_range:
        radians = tf.random.uniform(
            [], -cfg.rotation_range, cfg.rotation_range
        ) * (np.pi / 180.0)
        cos_a, sin_a = tf.cos(radians), tf.sin(radians)
        height = tf.cast(tf.shape(image)[0], tf.float32)
        width = tf.cast(tf.shape(image)[1], tf.float32)
        x_offset = (width - (cos_a * width - sin_a * height)) / 2.0
        y_offset = (height - (sin_a * width + cos_a * height)) / 2.0
        transform = tf.stack(
            [cos_a, -sin_a, x_offset, sin_a, cos_a, y_offset, 0.0, 0.0]
        )
        rotated = tf.raw_ops.ImageProjectiveTransformV3(
            images=tf.expand_dims(image, 0),
            transforms=tf.expand_dims(transform, 0),
            output_shape=tf.shape(image)[:2],
            fill_value=0.0,
            interpolation="BILINEAR",
            fill_mode="REFLECT",
        )
        image = tf.squeeze(rotated, 0)

    if cfg.shear_range:
        image = _random_shear(image, cfg.shear_range)

    # Random zoom of up to zoom_range: crop a sub-region then resize back.
    if cfg.zoom_range:
        scale = tf.random.uniform([], 1.0 - cfg.zoom_range, 1.0 + cfg.zoom_range)
        new_size = tf.cast(
            tf.round(tf.cast(cfg.image_size, tf.float32) * scale), tf.int32
        )
        image = tf.image.resize(image, new_size, method="bilinear")
        image = tf.image.resize_with_crop_or_pad(
            image, cfg.image_size[0], cfg.image_size[1]
        )

    # Brightness and contrast adjustment.
    low, high = cfg.brightness_range
    image = image * tf.random.uniform([], low, high)
    image = tf.image.random_contrast(image, *cfg.contrast_range)

    image = tf.clip_by_value(image, 0.0, 1.0)
    image.set_shape(cfg.input_shape)
    return image


def build_dataset(
    split: Split,
    cfg: DataConfig,
    *,
    batch_size: int,
    training: bool,
) -> tf.data.Dataset:
    """Build a batched tf.data pipeline yielding (image, one-hot label)."""
    dataset = tf.data.Dataset.from_tensor_slices((split.paths, split.labels))
    if training:
        dataset = dataset.shuffle(
            min(cfg.shuffle_buffer, max(len(split), 1)),
            seed=cfg.seed,
            reshuffle_each_iteration=True,
        )

    def _map(path: tf.Tensor, label: tf.Tensor):
        image = decode_image(path, cfg)
        if training:
            image = augment(image, cfg)
        return image, tf.one_hot(label, NUM_CLASSES)

    dataset = dataset.map(_map, num_parallel_calls=AUTOTUNE)
    dataset = dataset.batch(batch_size, drop_remainder=False)
    if cfg.prefetch:
        dataset = dataset.prefetch(AUTOTUNE)
    return dataset


def load_splits(cfg: DataConfig) -> DatasetSplits:
    """Index the dataset on disk and split it 70 / 15 / 15."""
    paths, labels = index_dataset(cfg)
    return stratified_split(paths, labels, cfg)


def save_split_manifest(splits: DatasetSplits, destination: Path) -> Path:
    """Persist the exact split so evaluation runs reuse the same test set."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        name: {
            "paths": getattr(splits, name).paths.tolist(),
            "labels": getattr(splits, name).labels.tolist(),
        }
        for name in ("train", "val", "test")
    }
    destination.write_text(json.dumps(payload), encoding="utf-8")
    return destination


def load_split_manifest(source: Path) -> DatasetSplits:
    payload = json.loads(Path(source).read_text(encoding="utf-8"))
    return DatasetSplits(
        **{
            name: Split(
                paths=np.asarray(payload[name]["paths"]),
                labels=np.asarray(payload[name]["labels"], dtype=np.int32),
            )
            for name in ("train", "val", "test")
        }
    )
