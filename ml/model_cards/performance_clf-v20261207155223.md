# Model Card: performance_clf

Model: performance_clf   Version: v20261207155223   Date: 2026-12-07   Provenance used: demo

## Purpose and intended use
Classify whether a video will perform above or below the creator's own rolling median.

## Not intended for
- Guaranteeing views, followers, or virality.
- Evaluating real-world validity if `Provenance used` is `demo`.

## Training data
- Window: 2026-06-30 to 2026-11-25
- Videos included: 34

## Features
weekday, hour_block, days_since_prev_upload, uploads_prev_7d, uploads_prev_30d, duration_s, is_short, title_length, has_number, has_question, has_devanagari, rolling_median_prev_5, rolling_median_prev_10, recent_trend_ratio

## Target
above_own_median (0/1)

## Split
Train 20, Val 7, Test 7

## Baseline and results
```json
{'model': {'precision': 0.5, 'recall': 1.0, 'f1': 0.6667}, 'baseline': {'precision': 0.2857, 'recall': 1.0, 'f1': 0.4444}, 'beats_baseline': True}
```

## Interval coverage
N/A

## Known limitations
Small beginner channels have high variance; platform algorithm shifts are unobservable;
below the data gate the API returns `insufficient_data`.

## Monitoring plan
Weekly check of stored predictions vs actual outcomes; deactivate if drift exceeds threshold.
