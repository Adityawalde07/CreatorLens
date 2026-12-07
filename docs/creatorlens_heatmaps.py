"""
creatorlens_heatmaps.py
Server-side heatmaps for CreatorLens AI (matplotlib only).

Place at: backend/app/services/charts/heatmaps.py
Install:  pip install matplotlib numpy pandas

Design rules
- Uses the object-oriented Figure API (NOT pyplot), so it is safe inside
  FastAPI workers: no global state, no figure leaks.
- Every function returns PNG (or SVG) bytes, ready for an API response
  or for embedding in PDF reports.
- Sparse cells are greyed out instead of faked: a beginner with 30 videos
  must not see a "best posting time" backed by one video.
"""
from __future__ import annotations

from io import BytesIO

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.figure import Figure

# ---- Brand palette (matches the lavender/purple UI) ----------------------
PURPLE, BLUE, INK, MUTED = "#6D4AFF", "#3B82F6", "#1F1B3A", "#8A86A6"
SEQ = LinearSegmentedColormap.from_list("cl_seq", ["#F3F0FF", "#B9A8FF", PURPLE])
DIV = LinearSegmentedColormap.from_list("cl_div", [BLUE, "#FFFFFF", PURPLE])
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _to_bytes(fig: Figure, fmt: str = "png", dpi: int = 160) -> bytes:
    buf = BytesIO()
    fig.savefig(buf, format=fmt, dpi=dpi, bbox_inches="tight", facecolor="white")
    return buf.getvalue()


def _style(ax, title: str, subtitle: str = "") -> None:
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color=INK, pad=22)
    if subtitle:
        ax.text(0, 1.03, subtitle, transform=ax.transAxes, fontsize=9, color=MUTED)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=INK, labelsize=9)


# 1) Best posting time (relative performance by weekday x time slot) --------
def posting_time_heatmap(df: pd.DataFrame, slot_hours: int = 4,
                         min_n: int = 2, fmt: str = "png") -> bytes:
    """df needs: published_at (datetime), views (number).
    Cell = median views of videos in that slot / channel median views.
    1.0x = typical for this creator. Cells with < min_n videos are greyed out.
    """
    d = df.dropna(subset=["published_at", "views"]).copy()
    base = d["views"].median()
    d["rel"] = d["views"] / base if base else np.nan
    d["day"] = d["published_at"].dt.dayofweek
    d["slot"] = d["published_at"].dt.hour // slot_hours
    n_slots = 24 // slot_hours

    rel = np.full((7, n_slots), np.nan)
    cnt = np.zeros((7, n_slots), dtype=int)
    for (day, slot), g in d.groupby(["day", "slot"]):
        cnt[day, slot] = len(g)
        if len(g) >= min_n:
            rel[day, slot] = g["rel"].median()

    fig = Figure(figsize=(8, 4.6))
    ax = fig.subplots()
    vmax = max(1.5, np.nanmax(rel)) if np.isfinite(rel).any() else 1.5
    norm = TwoSlopeNorm(vmin=0, vcenter=1.0, vmax=vmax)
    ax.imshow(np.where(cnt < min_n, 0.5, np.nan), cmap="Greys", vmin=0, vmax=3,
              aspect="auto", alpha=0.25)                      # greyed sparse cells
    im = ax.imshow(rel, cmap=DIV, norm=norm, aspect="auto")
    labels = [f"{s*slot_hours:02d}-{(s+1)*slot_hours:02d}h" for s in range(n_slots)]
    ax.set_xticks(range(n_slots), labels)
    ax.set_yticks(range(7), DAYS)
    for i in range(7):
        for j in range(n_slots):
            if cnt[i, j]:
                txt = f"{rel[i, j]:.1f}x\n(n={cnt[i, j]})" if cnt[i, j] >= min_n \
                    else f"n={cnt[i, j]}"
                ax.text(j, i, txt, ha="center", va="center", fontsize=7.5,
                        color=INK if cnt[i, j] >= min_n else MUTED)
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Views vs your typical video", color=MUTED, fontsize=8)
    cb.outline.set_visible(False)
    _style(ax, "When your videos performed best",
           f"Based on {len(d)} videos. Grey = too few videos to judge. "
           "This is a pattern in your past data, not a guarantee.")
    return _to_bytes(fig, fmt)


# 2) Metric correlation heatmap ---------------------------------------------
def correlation_heatmap(df: pd.DataFrame, cols: list[str], fmt: str = "png") -> bytes:
    """Spearman correlation (robust to outliers and skewed view counts)."""
    corr = df[cols].corr(method="spearman")
    fig = Figure(figsize=(6.4, 5.4))
    ax = fig.subplots()
    im = ax.imshow(corr.values, cmap=DIV, vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)), cols, rotation=35, ha="right")
    ax.set_yticks(range(len(cols)), cols)
    for i in range(len(cols)):
        for j in range(len(cols)):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if abs(v) > 0.6 else INK)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03).outline.set_visible(False)
    _style(ax, "How your metrics move together",
           "Correlation shows a link, not a cause.")
    return _to_bytes(fig, fmt)


# 3) Upload consistency calendar (GitHub style) -----------------------------
def upload_calendar_heatmap(dates: pd.Series, weeks: int = 26, fmt: str = "png") -> bytes:
    """dates: iterable of publish datetimes. Shows posting consistency."""
    s = pd.to_datetime(dates).dt.normalize()
    end = pd.Timestamp.today().normalize()
    end = end + pd.Timedelta(days=6 - end.dayofweek)          # end on Sunday
    start = end - pd.Timedelta(weeks=weeks) + pd.Timedelta(days=1)
    counts = s.value_counts()
    grid = np.full((7, weeks), np.nan)
    for w in range(weeks):
        for dow in range(7):
            day = start + pd.Timedelta(weeks=w, days=dow)
            if day <= pd.Timestamp.today().normalize():
                grid[dow, w] = counts.get(day, 0)

    fig = Figure(figsize=(10, 2.6))
    ax = fig.subplots()
    ax.imshow(grid, cmap=SEQ, vmin=0, vmax=max(2, np.nanmax(grid)), aspect="equal")
    ax.set_yticks(range(7), DAYS)
    months = [(w, (start + pd.Timedelta(weeks=w)).strftime("%b")) for w in range(weeks)
              if (start + pd.Timedelta(weeks=w)).day <= 7]
    ax.set_xticks([m[0] for m in months], [m[1] for m in months])
    total = int(np.nansum(grid))
    _style(ax, "Your upload consistency",
           f"{total} uploads in the last {weeks} weeks. Darker = more uploads that day.")
    return _to_bytes(fig, fmt)


# 4) Audience retention heatmap ---------------------------------------------
def retention_heatmap(curves: np.ndarray, labels: list[str], fmt: str = "png") -> bytes:
    """curves: shape (videos, bins) with values 0-1, e.g. 100 bins from the
    YouTube Analytics 'audienceWatchRatio' by elapsedVideoTimeRatio report.
    Reading it: a bright band that turns pale early = viewers leave early.
    """
    fig = Figure(figsize=(9, 0.55 * len(labels) + 1.8))
    ax = fig.subplots()
    im = ax.imshow(curves, cmap=SEQ, vmin=0, vmax=1, aspect="auto",
                   extent=[0, 100, len(labels), 0])
    ax.set_yticks(np.arange(len(labels)) + 0.5, labels)
    ax.set_xlabel("Position in video (%)", color=MUTED, fontsize=9)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.set_label("Viewers still watching", color=MUTED, fontsize=8)
    cb.outline.set_visible(False)
    _style(ax, "Where viewers drop off, video by video",
           "Newest video at the top. Look for where colour fades fastest.")
    return _to_bytes(fig, fmt)


# ---- Demo runner (SYNTHETIC data, for development only) --------------------
if __name__ == "__main__":
    import pathlib

    out = pathlib.Path("heatmaps_demo")
    out.mkdir(exist_ok=True)
    rng = np.random.default_rng(7)
    n = 90
    pub = pd.Timestamp.today() - pd.to_timedelta(rng.integers(0, 180, n), unit="D")
    pub = pub + pd.to_timedelta(rng.choice([8, 12, 17, 19, 21], n), unit="h")
    boost = np.where((pub.dayofweek.isin([1, 3])) & (pub.hour >= 16), 1.8, 1.0)
    demo = pd.DataFrame({
        "published_at": pub,
        "views": (rng.lognormal(6.5, 0.7, n) * boost).astype(int),
    })
    demo["likes"] = (demo["views"] * rng.uniform(0.02, 0.06, n)).astype(int)
    demo["comments"] = (demo["likes"] * rng.uniform(0.05, 0.2, n)).astype(int)
    demo["duration_min"] = rng.uniform(3, 18, n).round(1)
    demo["retention_pct"] = np.clip(60 - demo["duration_min"] * 1.5
                                    + rng.normal(0, 6, n), 10, 80)

    (out / "posting_time.png").write_bytes(posting_time_heatmap(demo))
    (out / "correlation.png").write_bytes(correlation_heatmap(
        demo, ["views", "likes", "comments", "duration_min", "retention_pct"]))
    (out / "upload_calendar.png").write_bytes(upload_calendar_heatmap(demo["published_at"]))
    x = np.linspace(0, 1, 100)
    curves = np.array([np.clip(np.exp(-x * k) * 0.95 + rng.normal(0, 0.01, 100), 0, 1)
                       for k in (1.2, 1.5, 0.9, 2.2, 1.1, 1.8)])
    (out / "retention.png").write_bytes(
        retention_heatmap(curves, [f"Video {i}" for i in range(6, 0, -1)]))
    print("Saved demo heatmaps in", out.resolve())
