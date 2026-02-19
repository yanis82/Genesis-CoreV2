from __future__ import annotations

from genesis_core.surrogate.model import build_synthetic_dataset


def test_build_synthetic_dataset_drone_shape() -> None:
    dataset = build_synthetic_dataset("drone", n_samples=12, seed=1)
    assert dataset.object_type == "drone"
    assert len(dataset.x) == 12
    assert len(dataset.y) == 12
    assert len(dataset.x[0]) == 9
    assert len(dataset.y[0]) == 4


def test_build_synthetic_dataset_table_shape() -> None:
    dataset = build_synthetic_dataset("table", n_samples=9, seed=2)
    assert dataset.object_type == "table"
    assert len(dataset.x) == 9
    assert len(dataset.y) == 9
    assert len(dataset.x[0]) == 6
    assert len(dataset.y[0]) == 3
