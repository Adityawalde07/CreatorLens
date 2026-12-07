"""Chronological splitting and baseline evaluators (F-2)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.metrics import (
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)


@dataclass
class ChronologicalSplit:
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame


def chronological_split(
    df: pd.DataFrame,
    *,
    train_frac: float = 0.6,
    val_frac: float = 0.2,
) -> ChronologicalSplit:
    """Split a time-sorted DataFrame strictly chronologically: train < val < test."""
    ordered = df.sort_values("published_at").reset_index(drop=True)
    n = len(ordered)
    if n < 10:
        raise ValueError("Need at least 10 rows for chronological train/val/test split.")
    train_end = max(1, int(n * train_frac))
    val_end = max(train_end + 1, int(n * (train_frac + val_frac)))
    if val_end >= n:
        val_end = n - 1
        train_end = max(1, val_end - 1)
    return ChronologicalSplit(
        train=ordered.iloc[:train_end].copy(),
        val=ordered.iloc[train_end:val_end].copy(),
        test=ordered.iloc[val_end:].copy(),
    )


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, and R^2 on regression predictions."""
    return {
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "rmse": round(float(root_mean_squared_error(y_true, y_pred)), 4),
        "r2": round(float(r2_score(y_true, y_pred)) if len(y_true) > 1 else 0.0, 4),
    }


def classification_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute precision, recall, and F1 for binary performance classification."""
    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
    }


def rolling_median_baseline_preds(df_split: pd.DataFrame, fallback_val: float) -> np.ndarray:
    """Predict each row using pre-publish rolling_median_prev_10 (or fallback training median)."""
    preds = df_split["rolling_median_prev_10"].to_numpy(dtype=float)
    return np.where(preds > 0, preds, fallback_val)
