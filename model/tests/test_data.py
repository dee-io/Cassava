"""Tests for the data pipeline (Sections 3.3 and 3.4)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cassavaguard.config import CLASS_NAMES, NUM_CLASSES, DataConfig
from cassavaguard.data import (
    build_dataset,
    compute_class_weights,
    index_dataset,
    load_split_manifest,
    save_split_manifest,
    stratified_split,
)


@pytest.fixture()
def imbalanced_labels() -> np.ndarray:
    # Deliberately mirrors the real imbalance of Figure 3.4: CMD (index 3) dominates.
    counts = {0: 100, 1: 200, 2: 150, 3: 1300, 4: 250}
    return np.concatenate(
        [np.full(count, label, dtype=np.int32) for label, count in counts.items()]
    )


def test_stratified_split_proportions(imbalanced_labels: np.ndarray) -> None:
    paths = np.array([f"img_{i}.jpg" for i in range(imbalanced_labels.size)])
    splits = stratified_split(paths, imbalanced_labels, DataConfig())

    total = imbalanced_labels.size
    assert len(splits.train) + len(splits.val) + len(splits.test) == total
    assert len(splits.train) == pytest.approx(total * 0.70, rel=0.01)
    assert len(splits.val) == pytest.approx(total * 0.15, rel=0.05)
    assert len(splits.test) == pytest.approx(total * 0.15, rel=0.05)


def test_split_is_disjoint(imbalanced_labels: np.ndarray) -> None:
    paths = np.array([f"img_{i}.jpg" for i in range(imbalanced_labels.size)])
    splits = stratified_split(paths, imbalanced_labels, DataConfig())

    train, val, test = set(splits.train.paths), set(splits.val.paths), set(splits.test.paths)
    assert not train & val
    assert not train & test
    assert not val & test
    assert len(train | val | test) == imbalanced_labels.size


def test_every_class_present_in_every_split(imbalanced_labels: np.ndarray) -> None:
    paths = np.array([f"img_{i}.jpg" for i in range(imbalanced_labels.size)])
    splits = stratified_split(paths, imbalanced_labels, DataConfig())

    for name in ("train", "val", "test"):
        distribution = getattr(splits, name).distribution
        assert all(distribution[cls] > 0 for cls in CLASS_NAMES), (name, distribution)


def test_split_is_deterministic(imbalanced_labels: np.ndarray) -> None:
    paths = np.array([f"img_{i}.jpg" for i in range(imbalanced_labels.size)])
    first = stratified_split(paths, imbalanced_labels, DataConfig(seed=7))
    second = stratified_split(paths, imbalanced_labels, DataConfig(seed=7))
    assert np.array_equal(first.test.paths, second.test.paths)


def test_split_proportions_must_sum_to_one() -> None:
    paths = np.array(["a.jpg"])
    labels = np.array([0], dtype=np.int32)
    with pytest.raises(ValueError, match="sum to 1.0"):
        stratified_split(paths, labels, DataConfig(train_split=0.8, val_split=0.3))


def test_class_weights_are_inversely_proportional(imbalanced_labels: np.ndarray) -> None:
    weights = compute_class_weights(imbalanced_labels)

    counts = np.bincount(imbalanced_labels, minlength=NUM_CLASSES)
    rarest = int(np.argmin(counts))
    most_common = int(np.argmax(counts))
    assert weights[rarest] > weights[most_common]
    # count * weight is constant across classes for the balanced heuristic.
    products = [counts[i] * weights[i] for i in range(NUM_CLASSES)]
    assert np.allclose(products, products[0])


def test_class_weights_handle_absent_class() -> None:
    weights = compute_class_weights(np.array([0, 0, 1, 1], dtype=np.int32))
    assert weights[4] == 0.0


def test_split_manifest_round_trip(tmp_path: Path, imbalanced_labels: np.ndarray) -> None:
    paths = np.array([f"img_{i}.jpg" for i in range(imbalanced_labels.size)])
    splits = stratified_split(paths, imbalanced_labels, DataConfig())

    destination = save_split_manifest(splits, tmp_path / "splits.json")
    restored = load_split_manifest(destination)

    assert np.array_equal(restored.test.paths, splits.test.paths)
    assert np.array_equal(restored.train.labels, splits.train.labels)


# --------------------------------------------------------------------------
# Filesystem-backed tests
# --------------------------------------------------------------------------
def _write_dummy_dataset(root: Path, per_class: int = 4) -> None:
    from PIL import Image

    for class_name in CLASS_NAMES:
        class_dir = root / class_name
        class_dir.mkdir(parents=True, exist_ok=True)
        for i in range(per_class):
            array = np.random.randint(0, 256, (64, 80, 3), dtype=np.uint8)
            Image.fromarray(array).save(class_dir / f"{class_name}_{i}.jpg")


def test_index_dataset_folder_layout(tmp_path: Path) -> None:
    _write_dummy_dataset(tmp_path)
    paths, labels = index_dataset(DataConfig(data_dir=tmp_path))

    assert paths.size == NUM_CLASSES * 4
    assert set(labels.tolist()) == set(range(NUM_CLASSES))


def test_index_dataset_csv_layout(tmp_path: Path) -> None:
    from PIL import Image

    images_dir = tmp_path / "train_images"
    images_dir.mkdir()
    rows = ["image_id,label"]
    for i in range(6):
        name = f"{i}.jpg"
        Image.fromarray(np.zeros((32, 32, 3), dtype=np.uint8)).save(images_dir / name)
        rows.append(f"{name},{i % NUM_CLASSES}")
    # A row pointing at a file that was never downloaded must be skipped, not crash.
    rows.append("missing.jpg,0")
    (tmp_path / "train.csv").write_text("\n".join(rows), encoding="utf-8")

    paths, labels = index_dataset(DataConfig(data_dir=tmp_path))
    assert paths.size == 6
    assert all(Path(p).exists() for p in paths)


def test_index_dataset_missing_directory(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="does not exist"):
        index_dataset(DataConfig(data_dir=tmp_path / "nope"))


def test_pipeline_output_shape_and_range(tmp_path: Path) -> None:
    _write_dummy_dataset(tmp_path, per_class=2)
    cfg = DataConfig(data_dir=tmp_path)
    paths, labels = index_dataset(cfg)
    splits = stratified_split(paths, labels, cfg)

    batch_images, batch_labels = next(
        iter(build_dataset(splits.train, cfg, batch_size=4, training=True))
    )

    # 3.3.1 resize to 224x224 and 3.3.2 normalise into [0, 1].
    assert tuple(batch_images.shape[1:]) == cfg.input_shape
    assert float(batch_images.numpy().min()) >= 0.0
    assert float(batch_images.numpy().max()) <= 1.0
    assert tuple(batch_labels.shape[1:]) == (NUM_CLASSES,)
    assert np.allclose(batch_labels.numpy().sum(axis=1), 1.0)


def test_validation_pipeline_is_not_augmented(tmp_path: Path) -> None:
    # Enough images per class that the 15% validation share is non-empty.
    _write_dummy_dataset(tmp_path, per_class=20)
    cfg = DataConfig(data_dir=tmp_path)
    paths, labels = index_dataset(cfg)
    splits = stratified_split(paths, labels, cfg)

    dataset = build_dataset(splits.val, cfg, batch_size=2, training=False)
    first = next(iter(dataset))[0].numpy()
    second = next(iter(dataset))[0].numpy()
    assert np.array_equal(first, second)
