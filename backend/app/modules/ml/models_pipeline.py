"""Model training pipelines, evaluation gates, anomaly detection, and model cards (F-3..F-13)."""

from __future__ import annotations

import pathlib
import pickle  # noqa: S403
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.holtwinters import Holt

from app.core.config import get_settings
from app.modules.ml.features import FEATURE_COLUMNS
from app.modules.ml.splitting import (
    chronological_split,
    classification_metrics,
    regression_metrics,
    rolling_median_baseline_preds,
)

# Data gates per docs/data-and-ml.md section 3
MIN_VIDEOS_VIEW_RANGE = 30
MIN_VIDEOS_ENGAGEMENT = 30
MIN_DAYS_SUB_FORECAST = 60
MIN_ITEMS_CLUSTERING = 20
MIN_ITEMS_ANOMALY = 30

RANDOM_SEED = 42


@dataclass
class TrainedArtifact:
    name: str
    version: str
    provenance: str
    beats_baseline: bool
    metrics: dict[str, Any]
    data_window: str
    card_path: str
    artifact_path: str


def _model_cards_dir() -> pathlib.Path:
    reg = pathlib.Path(get_settings().MODEL_REGISTRY_PATH)
    if reg.is_absolute():
        cards_dir = reg.parent / "model_cards"
    else:
        root = pathlib.Path(__file__).resolve().parents[4]
        cards_dir = root / "ml" / "model_cards"
    cards_dir.mkdir(parents=True, exist_ok=True)
    return cards_dir


def _artifacts_dir() -> pathlib.Path:
    p = pathlib.Path(get_settings().MODEL_REGISTRY_PATH)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_model_card(
    *,
    name: str,
    version: str,
    provenance: str,
    purpose: str,
    target: str,
    data_window: str,
    n_rows: int,
    split_summary: str,
    metrics: dict[str, Any],
    interval_coverage: float | None = None,
) -> str:
    """Write a structured model card following docs/data-and-ml.md section 6."""
    cards_dir = _model_cards_dir()
    card_file = cards_dir / f"{name}-{version}.md"
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    cov_line = f"{interval_coverage:.2%}" if interval_coverage is not None else "N/A"
    content = f"""# Model Card: {name}

Model: {name}   Version: {version}   Date: {today}   Provenance used: {provenance}

## Purpose and intended use
{purpose}

## Not intended for
- Guaranteeing views, followers, or virality.
- Evaluating real-world validity if `Provenance used` is `demo`.

## Training data
- Window: {data_window}
- Videos included: {n_rows}

## Features
{", ".join(FEATURE_COLUMNS)}

## Target
{target}

## Split
{split_summary}

## Baseline and results
```json
{metrics}
```

## Interval coverage
{cov_line}

## Known limitations
Small beginner channels have high variance; platform algorithm shifts are unobservable;
below the data gate the API returns `insufficient_data`.

## Monitoring plan
Weekly check of stored predictions vs actual outcomes; deactivate if drift exceeds threshold.
"""
    card_file.write_text(content, encoding="utf-8")
    return str(card_file.relative_to(_model_cards_dir().parent.parent))


def train_view_range_model(
    df: pd.DataFrame,
    *,
    provenance: str,
    version: str,
) -> TrainedArtifact | None:
    """Train 10th/50th/90th quantile gradient boosting for view ranges (F-3)."""
    if len(df) < MIN_VIDEOS_VIEW_RANGE:
        return None

    split = chronological_split(df)
    x_train = split.train[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_train = split.train["target_log_views"].to_numpy(dtype=float)
    x_test = split.test[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_test_views = split.test["target_views"].to_numpy(dtype=float)

    models: dict[str, GradientBoostingRegressor] = {}
    for q, label in ((0.1, "low"), (0.5, "mid"), (0.9, "high")):
        gb = GradientBoostingRegressor(
            loss="quantile",
            alpha=q,
            n_estimators=60,
            max_depth=3,
            learning_rate=0.06,
            random_state=RANDOM_SEED,
        )
        gb.fit(x_train, y_train)
        models[label] = gb

    pred_low = np.expm1(models["low"].predict(x_test))
    pred_mid = np.expm1(models["mid"].predict(x_test))
    pred_high = np.expm1(models["high"].predict(x_test))
    # Ensure monotonic quantiles
    stacked = np.sort(np.vstack([pred_low, pred_mid, pred_high]), axis=0)
    pred_low, pred_mid, pred_high = stacked[0], stacked[1], stacked[2]

    model_metrics = regression_metrics(y_test_views, pred_mid)
    fallback = float(np.median(split.train["target_views"].to_numpy(dtype=float)))
    base_preds = rolling_median_baseline_preds(split.test, fallback)
    base_metrics = regression_metrics(y_test_views, base_preds)

    coverage = float(np.mean((y_test_views >= pred_low) & (y_test_views <= pred_high)))
    beats_baseline = model_metrics["mae"] <= base_metrics["mae"]

    data_window = (
        f"{split.train['published_at'].min().date()} to {split.test['published_at'].max().date()}"
    )
    split_summary = (
        f"Train: {len(split.train)} ({split.train['published_at'].min().date()}.."
        f"{split.train['published_at'].max().date()}), "
        f"Val: {len(split.val)}, Test: {len(split.test)}"
    )
    full_metrics = {
        "model": model_metrics,
        "baseline": base_metrics,
        "interval_coverage": round(coverage, 4),
        "beats_baseline": beats_baseline,
    }
    card_path = write_model_card(
        name="view_range_gb",
        version=version,
        provenance=provenance,
        purpose="Predict 10th/50th/90th percentile view range for an upcoming video.",
        target="Views observed in snapshot (trained in log1p space)",
        data_window=data_window,
        n_rows=len(df),
        split_summary=split_summary,
        metrics=full_metrics,
        interval_coverage=coverage,
    )
    art_path = _artifacts_dir() / f"view_range_gb-{version}.pkl"
    with art_path.open("wb") as fh:
        pickle.dump({"models": models, "features": FEATURE_COLUMNS}, fh)

    return TrainedArtifact(
        name="view_range_gb",
        version=version,
        provenance=provenance,
        beats_baseline=beats_baseline,
        metrics=full_metrics,
        data_window=data_window,
        card_path=card_path,
        artifact_path=str(art_path),
    )


def train_engagement_model(
    df: pd.DataFrame,
    *,
    provenance: str,
    version: str,
) -> TrainedArtifact | None:
    """Train gradient boosting engagement rate predictor (F-4)."""
    if len(df) < MIN_VIDEOS_ENGAGEMENT:
        return None

    split = chronological_split(df)
    x_train = split.train[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_train = split.train["target_engagement"].to_numpy(dtype=float)
    x_test = split.test[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_test = split.test["target_engagement"].to_numpy(dtype=float)

    gb = GradientBoostingRegressor(
        n_estimators=50,
        max_depth=3,
        learning_rate=0.05,
        random_state=RANDOM_SEED,
    )
    gb.fit(x_train, y_train)
    preds = np.clip(gb.predict(x_test), 0.0, 1.0)
    model_metrics = regression_metrics(y_test, preds)
    base_val = float(np.median(y_train))
    base_metrics = regression_metrics(y_test, np.full_like(y_test, base_val))
    beats = model_metrics["mae"] <= base_metrics["mae"]

    data_window = (
        f"{split.train['published_at'].min().date()} to {split.test['published_at'].max().date()}"
    )
    full_metrics = {"model": model_metrics, "baseline": base_metrics, "beats_baseline": beats}
    card_path = write_model_card(
        name="engagement_gb",
        version=version,
        provenance=provenance,
        purpose="Predict expected engagement rate (likes+comments)/views.",
        target="engagement_rate",
        data_window=data_window,
        n_rows=len(df),
        split_summary=f"Train {len(split.train)}, Val {len(split.val)}, Test {len(split.test)}",
        metrics=full_metrics,
    )
    art_path = _artifacts_dir() / f"engagement_gb-{version}.pkl"
    with art_path.open("wb") as fh:
        pickle.dump({"model": gb, "features": FEATURE_COLUMNS}, fh)

    return TrainedArtifact(
        name="engagement_gb",
        version=version,
        provenance=provenance,
        beats_baseline=beats,
        metrics=full_metrics,
        data_window=data_window,
        card_path=card_path,
        artifact_path=str(art_path),
    )


def train_performance_classifier(
    df: pd.DataFrame,
    *,
    provenance: str,
    version: str,
) -> TrainedArtifact | None:
    """Train above/below own rolling-median classifier (F-6)."""
    if len(df) < MIN_VIDEOS_VIEW_RANGE:
        return None

    split = chronological_split(df)
    y_train = split.train["target_above_median"].to_numpy(dtype=int)
    if len(np.unique(y_train)) < 2:
        return None

    x_train = split.train[FEATURE_COLUMNS].to_numpy(dtype=float)
    x_test = split.test[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_test = split.test["target_above_median"].to_numpy(dtype=int)

    scaler = StandardScaler()
    x_train_s = scaler.fit_transform(x_train)
    x_test_s = scaler.transform(x_test)

    clf = LogisticRegression(random_state=RANDOM_SEED, max_iter=500)
    clf.fit(x_train_s, y_train)
    preds = clf.predict(x_test_s)
    model_metrics = classification_metrics(y_test, preds)

    majority = int(np.round(np.mean(y_train)))
    base_metrics = classification_metrics(y_test, np.full_like(y_test, majority))
    beats = model_metrics["f1"] >= base_metrics["f1"]

    data_window = (
        f"{split.train['published_at'].min().date()} to {split.test['published_at'].max().date()}"
    )
    full_metrics = {"model": model_metrics, "baseline": base_metrics, "beats_baseline": beats}
    card_path = write_model_card(
        name="performance_clf",
        version=version,
        provenance=provenance,
        purpose=(
            "Classify whether a video will perform above or below the creator's own rolling median."
        ),
        target="above_own_median (0/1)",
        data_window=data_window,
        n_rows=len(df),
        split_summary=f"Train {len(split.train)}, Val {len(split.val)}, Test {len(split.test)}",
        metrics=full_metrics,
    )
    art_path = _artifacts_dir() / f"performance_clf-{version}.pkl"
    with art_path.open("wb") as fh:
        pickle.dump({"scaler": scaler, "model": clf, "features": FEATURE_COLUMNS}, fh)

    return TrainedArtifact(
        name="performance_clf",
        version=version,
        provenance=provenance,
        beats_baseline=beats,
        metrics=full_metrics,
        data_window=data_window,
        card_path=card_path,
        artifact_path=str(art_path),
    )


def forecast_subscribers(follower_series: list[int], horizon_days: int = 30) -> dict[str, Any]:
    """Forecast subscriber growth range using statsmodels Holt linear trend (F-5)."""
    if len(follower_series) < MIN_DAYS_SUB_FORECAST:
        return {
            "status": "insufficient_data",
            "needed": (
                f"At least {MIN_DAYS_SUB_FORECAST} daily snapshots needed "
                f"(have {len(follower_series)})."
            ),
            "horizon_days": horizon_days,
        }

    arr = np.asarray(follower_series, dtype=float)
    fit = Holt(arr, initialization_method="estimated").fit(optimized=True)
    forecast = fit.forecast(horizon_days)
    resid_std = float(np.std(arr - fit.fittedvalues))
    mid = int(round(float(forecast[-1])))
    margin = max(5, int(round(1.28 * resid_std * np.sqrt(horizon_days / 7.0))))
    current = int(arr[-1])
    return {
        "status": "ok",
        "horizon_days": horizon_days,
        "current_followers": current,
        "low": max(current, mid - margin),
        "mid": max(current, mid),
        "high": max(current, mid + margin),
        "caveat": (
            "Time-series projection based on past daily growth; actual growth depends on upload "
            "cadence and audience response."
        ),
    }


def detect_anomalies_and_explain(df: pd.DataFrame) -> dict[str, Any]:
    """Detect outlier videos using IsolationForest + robust MAD z-score (F-7, F-13)."""
    if len(df) < MIN_ITEMS_ANOMALY:
        return {
            "status": "insufficient_data",
            "needed": f"At least {MIN_ITEMS_ANOMALY} items needed (have {len(df)}).",
            "anomalies": [],
        }

    views = df["target_views"].to_numpy(dtype=float)
    eng = df["target_engagement"].to_numpy(dtype=float)
    med_v = float(np.median(views))
    mad_v = float(np.median(np.abs(views - med_v))) or 1.0
    robust_z = 0.6745 * (views - med_v) / mad_v

    iso = IsolationForest(contamination=0.1, random_state=RANDOM_SEED)
    iso_flags = iso.fit_predict(np.column_stack([np.log1p(views), eng]))

    feature_means = df[FEATURE_COLUMNS].mean()
    anomalies: list[dict[str, Any]] = []
    for idx, row in df.iterrows():
        pos = df.index.get_loc(idx)
        z = float(robust_z[pos])  # type: ignore[index]
        is_iso = bool(iso_flags[pos] == -1)  # type: ignore[index]
        if abs(z) >= 2.0 or is_iso:
            # Feature attribution: top deviations from channel averages (F-13)
            deltas = []
            for col in ("title_length", "days_since_prev_upload", "duration_s", "hour_block"):
                diff = float(row[col]) - float(feature_means[col])
                if abs(diff) > 0.5:
                    deltas.append(
                        {
                            "feature": col,
                            "value": round(float(row[col]), 2),
                            "delta_vs_avg": round(diff, 2),
                        }
                    )
            direction = "high_outlier" if z >= 0 else "low_outlier"
            anomalies.append(
                {
                    "content_id": row["content_id"],
                    "title": row["title"],
                    "views": int(row["target_views"]),
                    "robust_z": round(z, 2),
                    "kind": direction,
                    "feature_attributions": deltas[:3],
                }
            )

    return {"status": "ok", "anomalies": anomalies}


def predict_from_artifact(
    artifact_path: str,
    draft_features: pd.DataFrame,
) -> tuple[float, float, float]:
    """Load saved quantile GB artifact and return (low, mid, high) view predictions."""
    with pathlib.Path(artifact_path).open("rb") as fh:
        payload = pickle.load(fh)  # noqa: S301
    models = payload["models"]
    cols = payload["features"]
    x = draft_features[cols].to_numpy(dtype=float)
    low = float(np.expm1(models["low"].predict(x)[0]))
    mid = float(np.expm1(models["mid"].predict(x)[0]))
    high = float(np.expm1(models["high"].predict(x)[0]))
    ordered = sorted([max(0.0, low), max(0.0, mid), max(0.0, high)])
    return round(ordered[0], 1), round(ordered[1], 1), round(ordered[2], 1)
