"""Surrogate modeling package."""

from genesis_core.surrogate.model import (
    SurrogateArtifact,
    SurrogateDataset,
    build_synthetic_dataset,
    deserialize_artifact,
    generate_designs_with_surrogate,
    predict_with_artifact,
    serialize_artifact,
    train_surrogate,
)

__all__ = [
    "SurrogateArtifact",
    "SurrogateDataset",
    "build_synthetic_dataset",
    "train_surrogate",
    "predict_with_artifact",
    "serialize_artifact",
    "deserialize_artifact",
    "generate_designs_with_surrogate",
]
