"""Deterministic rule + statistics diagnosis engine and health score calculator (E-3..E-6)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from statistics import median
from typing import Any

from app.modules.analytics.schemas import ContentMetricsItem
from app.modules.diagnosis.schemas import HealthComponent, HealthScoreBreakdown


@dataclass
class DiagnosedFinding:
    code: str
    problem: str
    evidence: dict[str, Any]
    possible_cause: str
    confidence: str
    action: str
    monitor_metric: str


def _confidence_from_count(n: int, strong_signal: bool) -> str:
    if n < 8:
        return "low"
    if n >= 20 and strong_signal:
        return "high"
    return "medium"


def compute_health_score(
    items: list[ContentMetricsItem],
    *,
    is_demo: bool = False,
) -> HealthScoreBreakdown:
    """Compute a transparent 0-100 channel health score from 4 observable components."""
    if not items:
        return HealthScoreBreakdown(
            total_score=0,
            label="Not enough data yet",
            how_is_this_calculated=(
                "The score combines upload consistency (25), engagement rate (25), "
                "retention ratio (25), and recent view trend (25). Connect a channel "
                "or upload CSV data to calculate your score."
            ),
            components=[],
            is_demo=is_demo,
        )

    ordered = sorted(items, key=lambda x: x.published_at)
    # 1. Consistency (0-25): based on median & max gap in last 60 days
    now = datetime.now(UTC)
    recent_60 = [i for i in ordered if i.published_at >= now - timedelta(days=60)]
    if len(recent_60) >= 2:
        gaps = [
            max(
                1.0,
                (recent_60[k].published_at - recent_60[k - 1].published_at).total_seconds() / 86400,
            )
            for k in range(1, len(recent_60))
        ]
        max_gap = max(gaps)
        consistency = max(5, min(25, int(round(25 - max(0.0, max_gap - 7) * 1.1))))
        cons_summary = f"Max upload gap in last 60 days: {max_gap:.0f} days."
    else:
        consistency = 10
        cons_summary = f"Only {len(recent_60)} upload(s) in the last 60 days."

    # 2. Engagement (0-25): median (likes+comments)/views, benchmarked around 4%
    eng_vals = [i.engagement_rate for i in ordered if i.views > 0]
    med_eng = float(median(eng_vals)) if eng_vals else 0.0
    engagement = max(4, min(25, int(round((med_eng / 0.05) * 25))))
    eng_summary = f"Median engagement rate is {med_eng * 100:.1f}% across {len(eng_vals)} items."

    # 3. Retention (0-25): avg_view_duration / duration_s
    ret_ratios = [
        min(1.0, i.avg_view_duration / i.duration_s)
        for i in ordered
        if i.avg_view_duration is not None and i.duration_s > 0
    ]
    if ret_ratios:
        med_ret = float(median(ret_ratios))
        retention = max(4, min(25, int(round((med_ret / 0.55) * 25))))
        ret_summary = f"Median average percentage viewed is {med_ret * 100:.0f}%."
    else:
        retention = 15
        ret_summary = "Retention data unavailable for this platform/export; neutral weight applied."

    # 4. Trend (0-25): recent 28d median views vs prior 28d median views
    cur_28 = [i.views for i in ordered if i.published_at >= now - timedelta(days=28)]
    prev_28 = [
        i.views
        for i in ordered
        if now - timedelta(days=56) <= i.published_at < now - timedelta(days=28)
    ]
    if cur_28 and prev_28 and median(prev_28) > 0:
        ratio = float(median(cur_28)) / float(median(prev_28))
        trend_score = max(4, min(25, int(round(ratio * 18))))
        delta_pct = (ratio - 1.0) * 100
        trend_summary = f"Recent 28-day median views changed {delta_pct:+.0f}% vs prior 28 days."
    else:
        trend_score = 16
        trend_summary = "Need uploads across two 28-day windows to score trend directly."

    total = consistency + engagement + retention + trend_score
    label = (
        "Strong Performance"
        if total >= 80
        else "Good Performance"
        if total >= 65
        else "Needs Attention"
    )
    return HealthScoreBreakdown(
        total_score=total,
        label=label,
        how_is_this_calculated=(
            "Calculated deterministically from four equal 25-point pillars: upload consistency, "
            "median engagement rate, average watch retention (or neutral 15 if unavailable), and "
            "28-day median view trend against your own prior period."
        ),
        components=[
            HealthComponent(
                name="Upload Consistency",
                score=consistency,
                max_score=25,
                summary=cons_summary,
            ),
            HealthComponent(
                name="Audience Engagement",
                score=engagement,
                max_score=25,
                summary=eng_summary,
            ),
            HealthComponent(
                name="Watch Retention",
                score=retention,
                max_score=25,
                summary=ret_summary,
            ),
            HealthComponent(
                name="View Trend",
                score=trend_score,
                max_score=25,
                summary=trend_summary,
            ),
        ],
        is_demo=is_demo,
    )


def detect_findings(
    items: list[ContentMetricsItem],
    *,
    now: datetime | None = None,
    retention_drop_pct: int | None = None,
) -> list[DiagnosedFinding]:
    """Evaluate statistical rules over creator items to produce evidence-backed findings."""
    if len(items) < 3:
        return []

    ref_now = now or datetime.now(UTC)
    ordered = sorted(items, key=lambda x: x.published_at)
    findings: list[DiagnosedFinding] = []

    # Separate long-form vs shorts for retention/CTR fairness (E-7)
    long_form = [i for i in ordered if i.kind == "video" and i.duration_s > 60]
    eval_items = long_form if len(long_form) >= 4 else ordered

    # 1. Irregular uploads (gap >= 12 days in last 90 days)
    recent_90 = [i for i in ordered if i.published_at >= ref_now - timedelta(days=90)]
    if len(recent_90) >= 3:
        gaps = [
            round(
                (recent_90[k].published_at - recent_90[k - 1].published_at).total_seconds() / 86400,
                1,
            )
            for k in range(1, len(recent_90))
        ]
        max_gap = max(gaps)
        med_gap = float(median(gaps))
        if max_gap >= 12.0 and (med_gap == 0 or max_gap >= max(12.0, med_gap * 2.0)):
            findings.append(
                DiagnosedFinding(
                    code="irregular_uploads",
                    problem="Your upload schedule had a long gap recently.",
                    evidence={
                        "period": "last_90_days",
                        "max_gap_days": max_gap,
                        "median_gap_days": round(med_gap, 1),
                        "uploads_checked": len(recent_90),
                    },
                    possible_cause=(
                        "Long breaks between uploads can reduce returning-viewer momentum "
                        "and make topic testing slower."
                    ),
                    confidence=_confidence_from_count(len(recent_90), max_gap >= 15),
                    action=(
                        "Batch-outline 2 videos ahead of time and aim for a realistic weekly or "
                        "bi-weekly schedule."
                    ),
                    monitor_metric="upload_gap_days",
                )
            )

    # 2. Low CTR on recent videos
    ctr_items = [i for i in eval_items if i.ctr is not None]
    if len(ctr_items) >= 4:
        recent_ctr = [i.ctr for i in ctr_items[-5:] if i.ctr is not None]
        baseline_ctr = [i.ctr for i in ctr_items[:-5] if i.ctr is not None] or recent_ctr
        med_recent_ctr = float(median(recent_ctr))
        med_base_ctr = float(median(baseline_ctr))
        if med_recent_ctr < 0.035 or (med_base_ctr > 0 and med_recent_ctr <= med_base_ctr * 0.78):
            findings.append(
                DiagnosedFinding(
                    code="low_ctr",
                    problem="Fewer viewers are clicking your recent titles and thumbnails.",
                    evidence={
                        "period": "recent_5_videos",
                        "recent_median_ctr_pct": round(med_recent_ctr * 100, 2),
                        "baseline_median_ctr_pct": round(med_base_ctr * 100, 2),
                        "sample_size": len(ctr_items),
                    },
                    possible_cause=(
                        "Recent titles may be too broad or thumbnails may have low contrast "
                        "or too much small text on mobile screens."
                    ),
                    confidence=_confidence_from_count(len(ctr_items), med_recent_ctr < 0.03),
                    action=(
                        "Test a clearer curiosity gap in your next title and keep thumbnail text "
                        "to 3-4 high-contrast words."
                    ),
                    monitor_metric="ctr",
                )
            )

    # 3. Low retention / early drop-off
    ret_items = [
        (i, min(1.0, i.avg_view_duration / i.duration_s))
        for i in eval_items
        if i.avg_view_duration is not None and i.duration_s > 0
    ]
    if len(ret_items) >= 4:
        recent_ret = [r for _, r in ret_items[-5:]]
        base_ret = [r for _, r in ret_items[:-5]] or recent_ret
        med_rec_ret = float(median(recent_ret))
        med_base_ret = float(median(base_ret))
        if med_rec_ret < 0.36 or (med_base_ret > 0 and med_rec_ret <= med_base_ret * 0.8):
            ev: dict[str, Any] = {
                "period": "recent_5_videos",
                "recent_retention_pct": round(med_rec_ret * 100, 1),
                "baseline_retention_pct": round(med_base_ret * 100, 1),
                "sample_size": len(ret_items),
            }
            if retention_drop_pct is not None:
                ev["steepest_drop_off_pct"] = retention_drop_pct
            findings.append(
                DiagnosedFinding(
                    code="low_retention",
                    problem="Viewers are leaving your recent videos earlier than your baseline.",
                    evidence=ev,
                    possible_cause=(
                        "Long intros or delayed payoff in the opening 15-30 seconds can cause "
                        "early viewer drop-off."
                    ),
                    confidence=_confidence_from_count(len(ret_items), med_rec_ret < 0.32),
                    action=(
                        "Show the promised result or hook in the first 15 seconds before "
                        "introducing channel housekeeping."
                    ),
                    monitor_metric="avg_view_duration",
                )
            )

    # 4. Low engagement rate
    eng_items = [(i, i.engagement_rate) for i in ordered if i.views >= 20]
    if len(eng_items) >= 4:
        recent_eng = [r for _, r in eng_items[-5:]]
        base_eng = [r for _, r in eng_items[:-5]] or recent_eng
        med_rec_eng = float(median(recent_eng))
        med_base_eng = float(median(base_eng))
        if med_rec_eng < 0.025 or (med_base_eng > 0 and med_rec_eng <= med_base_eng * 0.72):
            findings.append(
                DiagnosedFinding(
                    code="low_engagement",
                    problem="Recent posts received fewer likes and comments per view.",
                    evidence={
                        "period": "recent_5_items",
                        "recent_engagement_pct": round(med_rec_eng * 100, 2),
                        "baseline_engagement_pct": round(med_base_eng * 100, 2),
                        "sample_size": len(eng_items),
                    },
                    possible_cause=(
                        "Viewers may watch passively when there is no specific question or "
                        "discussion prompt tied to the topic."
                    ),
                    confidence=_confidence_from_count(len(eng_items), med_rec_eng < 0.02),
                    action=(
                        "End with one specific question viewers can answer in a single sentence "
                        "and pin a starter comment."
                    ),
                    monitor_metric="engagement_rate",
                )
            )

    # 5. Declining views across consecutive 28-day windows
    cur_28 = [i.views for i in ordered if i.published_at >= ref_now - timedelta(days=28)]
    prev_28 = [
        i.views
        for i in ordered
        if ref_now - timedelta(days=56) <= i.published_at < ref_now - timedelta(days=28)
    ]
    if len(cur_28) >= 2 and len(prev_28) >= 2 and median(prev_28) > 0:
        cur_med = float(median(cur_28))
        prev_med = float(median(prev_28))
        pct_change = ((cur_med - prev_med) / prev_med) * 100.0
        if pct_change <= -20.0:
            findings.append(
                DiagnosedFinding(
                    code="declining_views",
                    problem="Views per upload dipped compared with the previous 28 days.",
                    evidence={
                        "period": "last_28d_vs_prior_28d",
                        "current_median_views": round(cur_med, 1),
                        "previous_median_views": round(prev_med, 1),
                        "change_pct": round(pct_change, 1),
                    },
                    possible_cause=(
                        "Lower click-through rate, longer upload gaps, or topic shifts may be "
                        "reducing initial reach."
                    ),
                    confidence=_confidence_from_count(
                        len(cur_28) + len(prev_28), pct_change <= -30
                    ),
                    action=(
                        "Revisit the topic format from your top 3 past videos and test a tighter "
                        "title + opening hook."
                    ),
                    monitor_metric="views",
                )
            )

    return findings
