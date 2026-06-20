from __future__ import annotations

import os

import numpy as np


def normalize_scores(scores) -> np.ndarray:
    arr = np.asarray(scores, dtype=float)
    if arr.size == 0:
        return arr
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    min_value = float(arr.min())
    max_value = float(arr.max())
    if max_value - min_value <= 1e-12:
        if max_value > 0:
            return np.ones_like(arr, dtype=float)
        return np.zeros_like(arr, dtype=float)
    return (arr - min_value) / (max_value - min_value)


def hybrid_scores(embedding_scores, keyword_scores, embedding_weight: float | None = None) -> np.ndarray:
    if embedding_weight is None:
        embedding_weight = float(os.getenv("HYBRID_EMBEDDING_WEIGHT", "0.72"))
    embedding_weight = min(max(float(embedding_weight), 0.0), 1.0)
    keyword_weight = 1.0 - embedding_weight
    return (
        embedding_weight * normalize_scores(embedding_scores)
        + keyword_weight * normalize_scores(keyword_scores)
    )
