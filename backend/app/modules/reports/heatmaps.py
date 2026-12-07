"""Server-side matplotlib heatmaps for CreatorLens AI (adapted from docs/creatorlens_heatmaps.py).

Uses the object-oriented Figure API (never pyplot) so worker/API threads stay safe.
Sparse cells (< min_n) are greyed out rather than faked.
"""

from __future__ import annotations

from io import BytesIO
from typing import Any

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.figure import Figure

PURPLE, BLUE, INK, MUTED = "#6D4AFF", "#3B82F6", "#1F1B3A", "#8A86A6"
SEQ = LinearSegmentedColormap.from_list("cl_seq", ["#F3F0FF", "#B9A8FF", PURPLE])
DIV = LinearSegmentedColormap.from_list("cl_div", [BLUE, "#FFFFFF", PURPLE])
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _to_bytes(fig: Figure, fmt: str = "png", dpi: int = 160) -> bytes:
    buf = BytesIO()
    fig.savefig(buf, format=fmt, dpi=dpi, bbox_inches="tight", facecolor="white")
    return buf.getvalue()


def _style(ax: Any, title: str, subtitle: str = "") -> None:
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=22)
    if subtitle:
        ax.text(0, 1.03, subtitle, transform=ax.transAxes, fontsize=9, color=MUTED)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=INK, labelsize=9)


def empty_chart_image(title: str, reason: str, fmt: str = "png") -> bytes:
    """Render an honest placeholder chart when insufficient data exists."""
    fig = Figure(figsize=(7.5, 3.2))
    ax = fig.subplots()
    ax.axis("off")
    ax.text(0.5, 0.62, title, ha="center", va="center", fontsize=13, fontweight="bold", color=INK)
    ax.text(0.5, 0.40, reason, ha="center", va="center", fontsize=10, color=MUTED, wrap=True)
    return _to_bytes(fig, fmt=fmt)


def posting_time_heatmap(
    df: pd.DataFrame,
    slot_hours: int = 4,
    min_n: int = 2,
    fmt: str = "png",
) -> bytes:
    """df needs: published_at (datetime), views (number). Sparse cells (< min_n) are greyed out."""
    d = df.dropna(subset=["published_at", "views"]).copy()
    if d.empty:
        return empty_chart_image(
            "When your videos performed best",
            "Not enough uploaded videos yet to build a posting-time heatmap.",
            fmt=fmt,
        )

    d["published_at"] = pd.to_datetime(d["published_at"], utc=True)
    base = float(d["views"].median())
    d["rel"] = d["views"] / base if base else np.nan
    d["day"] = d["published_at"].dt.day_of_week
    d["slot"] = d["published_at"].dt.hour // slot_hours
    n_slots = 24 // slot_hours

    rel = np.full((7, n_slots), np.nan)
    cnt = np.zeros((7, n_slots), dtype=int)
    for (day, slot), g in d.groupby(["day", "slot"]):
        day_i, slot_i = int(day), int(slot)  # type: ignore[arg-type]
        cnt[day_i, slot_i] = len(g)
        if len(g) >= min_n:
            rel[day_i, slot_i] = float(g["rel"].median())

    fig = Figure(figsize=(8, 4.6))
    ax = fig.subplots()
    vmax = max(1.5, float(np.nanmax(rel))) if np.isfinite(rel).any() else 1.5
    norm = TwoSlopeNorm(vmin=0, vcenter=1.0, vmax=vmax)
    ax.imshow(
        np.where(cnt < min_n, 0.5, np.nan),
        cmap="Greys",
        vmin=0,
        vmax=3,
        aspect="auto",
        alpha=0.25,
    )
    im = ax.imshow(rel, cmap=DIV, norm=norm, aspect="auto")
    labels = [f"{s * slot_hours:02d}-{(s + 1) * slot_hours:02d}h" for s in range(n_slots)]
    ax.set_xticks(range(n_slots), labels)
    ax.set_yticks(range(7), DAYS)
    for i in range(7):
        for j in range(n_slots):
            if cnt[i, j]:
                txt = (
                    f"{rel[i, j]:.1f}x\n(n={cnt[i, j]})" if cnt[i, j] >= min_n else f"n={cnt[i, j]}"
                )
                ax.text(
                    j,
                    i,
                    txt,
                    ha="center",
                    va="center",
                    fontsize=7.5,
                    color=INK if cnt[i, j] >= min_n else MUTED,
                )
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Views vs your typical video", color=MUTED, fontsize=8)
    cb.outline.set_visible(False)
    _style(
        ax,
        "When your videos performed best",
        f"Based on {len(d)} videos. Grey = too few videos to judge. "
        "Pattern in past data, not a guarantee.",
    )
    return _to_bytes(fig, fmt=fmt)


def correlation_heatmap(df: pd.DataFrame, cols: list[str], fmt: str = "png") -> bytes:
    """Spearman correlation across available numeric metric columns."""
    valid_cols = [c for c in cols if c in df.columns and df[c].notna().sum() >= 3]
    if len(valid_cols) < 2 or len(df) < 3:
        return empty_chart_image(
            "How your metrics move together",
            "Need at least 3 videos with 2+ numeric metrics to compute Spearman correlation.",
            fmt=fmt,
        )

    corr = df[valid_cols].corr(method="spearman").fillna(0.0)
    fig = Figure(figsize=(6.4, 5.4))
    ax = fig.subplots()
    im = ax.imshow(corr.values, cmap=DIV, vmin=-1, vmax=1)
    ax.set_xticks(range(len(valid_cols)), valid_cols, rotation=35, ha="right")
    ax.set_yticks(range(len(valid_cols)), valid_cols)
    for i in range(len(valid_cols)):
        for j in range(len(valid_cols)):
            v = float(corr.values[i, j])
            ax.text(
                j,
                i,
                f"{v:.2f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if abs(v) > 0.6 else INK,
            )
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03).outline.set_visible(False)
    _style(ax, "How your metrics move together", "Correlation shows a link, not a cause.")
    return _to_bytes(fig, fmt=fmt)


def upload_calendar_heatmap(dates: pd.Series, weeks: int = 26, fmt: str = "png") -> bytes:
    """GitHub-style upload consistency calendar."""
    if dates.empty:
        return empty_chart_image(
            "Your upload consistency",
            "No published items yet to build an upload calendar.",
            fmt=fmt,
        )

    s = pd.to_datetime(dates, utc=True).dt.tz_convert(None).dt.normalize()
    today = pd.Timestamp.today().normalize()
    end = today + pd.Timedelta(days=6 - today.day_of_week)
    start = end - pd.Timedelta(weeks=weeks) + pd.Timedelta(days=1)
    counts = s.value_counts()
    grid = np.full((7, weeks), np.nan)
    for w in range(weeks):
        for dow in range(7):
            day = start + pd.Timedelta(weeks=w, days=dow)
            if day <= today:
                grid[dow, w] = float(counts.get(day, 0))

    fig = Figure(figsize=(10, 2.6))
    ax = fig.subplots()
    vmax = max(2.0, float(np.nanmax(grid))) if np.isfinite(grid).any() else 2.0
    ax.imshow(grid, cmap=SEQ, vmin=0, vmax=vmax, aspect="equal")
    ax.set_yticks(range(7), DAYS)
    months = [
        (w, (start + pd.Timedelta(weeks=w)).strftime("%b"))
        for w in range(weeks)
        if (start + pd.Timedelta(weeks=w)).day <= 7
    ]
    ax.set_xticks([m[0] for m in months], [m[1] for m in months])
    total = int(np.nansum(grid))
    _style(
        ax,
        "Your upload consistency",
        f"{total} uploads in the last {weeks} weeks. Darker = more uploads that day.",
    )
    return _to_bytes(fig, fmt=fmt)


def retention_heatmap(curves: np.ndarray, labels: list[str], fmt: str = "png") -> bytes:
    """Audience retention heatmap across recent videos (bins 0-100%)."""
    if curves.size == 0 or not labels:
        return empty_chart_image(
            "Where viewers drop off, video by video",
            "Retention curves are not yet available for this channel.",
            fmt=fmt,
        )

    fig = Figure(figsize=(9, max(2.6, 0.55 * len(labels) + 1.8)))
    ax = fig.subplots()
    im = ax.imshow(
        curves,
        cmap=SEQ,
        vmin=0,
        vmax=1,
        aspect="auto",
        extent=(0.0, 100.0, float(len(labels)), 0.0),
    )
    ax.set_yticks(np.arange(len(labels)) + 0.5, labels)
    ax.set_xlabel("Position in video (%)", color=MUTED, fontsize=9)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.set_label("Viewers still watching", color=MUTED, fontsize=8)
    cb.outline.set_visible(False)
    _style(
        ax,
        "Where viewers drop off, video by video",
        "Newest video at the top. Look for where colour fades fastest.",
    )
    return _to_bytes(fig, fmt=fmt)
