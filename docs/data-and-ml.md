# CreatorLens AI: Data Strategy and ML Plan

The hardest problem in this project is data, not code. Beginner channels have few videos, and no large clean creator dataset exists for us to use. This file says where data comes from, what each model needs, and how we avoid fooling ourselves. Numeric thresholds are starting values to validate with real data.

## 1. Data sources and provenance

Every row carries a `provenance` tag, and evaluation reports state which provenance was used.

| Source | Provenance tag | Use |
|---|---|---|
| Official APIs with creator authorisation | `api` | Main source for analytics, findings and per-creator models |
| User-uploaded CSV exports | `csv` | Fallback when API access is unavailable |
| Public data through official APIs (titles, public counts, dates) | `public` | Benchmarking, topic gaps; never presented as private analytics |
| Public datasets with suitable licences | `external` | Research and pretraining ideas only after checking licence and relevance |
| Synthetic data | `demo` | Development, tests and demo mode only; never used to claim validity |

Never scrape. Never combine `demo` data into evaluation of real models.

## 2. Modelling approach in three tiers

1. **Per-creator statistics (default).** Rolling medians, percentile versus the creator's own baseline, change-point detection, simple forecasts. Works with little data and is easy to explain.
2. **Per-creator ML (when enough data).** Quantile gradient boosting and similar, only above the data gate and only if it beats the baseline.
3. **Pooled models (only with consent).** Trained across consenting creators to learn general patterns (for example which title or timing features relate to relative performance). Needs a clear consent record, anonymisation and a larger dataset; likely a later-in-life improvement rather than a launch dependency.

## 3. Data gates (starting values)

| Output | Minimum before shown |
|---|---|
| Basic analytics and comparisons | Any data, with a note when little |
| Findings that need trends | About 8 or more uploads in the comparison window, or the finding says confidence is low |
| View range model | About 30 or more videos with consistent metrics |
| Engagement model | About 30 or more videos |
| Subscriber forecast | About 60 or more daily points |
| Clustering and idea validator | About 20 or more videos with text |
| Anomaly detection | About 30 or more data points |

Below a gate the API returns `insufficient_data` with what is needed. Validate and adjust gates from evaluation results.

## 4. Feature definitions (first set)

All features are computed using only information available **before** the prediction time.

| Group | Features |
|---|---|
| Timing | Weekday, hour block, days since previous upload, uploads in the previous 7, 30 days |
| Content | Duration, kind (long-form or short), title length, has number, has question, title language, topic cluster id |
| Creator state | Rolling median views of the previous 5 and 10 videos, trend of recent views, subscriber count at publish |
| Thumbnail | Brightness, contrast, clutter score, face present, text area share (from `vision`) |
| Early signals (separate model, optional) | Views, likes and impressions after 24 hours for forecasting final performance |

Targets: views after a fixed window (for example 7 or 28 days) expressed relative to the creator's baseline; engagement rate; above-or-below-median class.

Important: use a fixed observation window per video. Comparing a new video's views with an old video's lifetime views is a leakage and fairness trap.

## 5. Evaluation protocol

- **Chronological split:** oldest rows train, middle validate, newest test. For small data use rolling-origin (expanding window) evaluation.
- **Baselines:** rolling median of previous videos; for classification, always predicting the majority class.
- **Metrics:** regression MAE, RMSE, R², plus interval coverage for range models; classification precision, recall, F1; forecasting MAE and MAPE with caution for small values.
- **Cross-validation:** time-series cross-validation only (never random folds).
- **Hyperparameter tuning:** on validation only; test set touched once.
- **Acceptance rule:** a model is activated only if it beats the baseline on the test period and passes the leakage checks in `testing.md`.
- **Reporting:** results in plain words to users ("typical error is about X views"), full numbers in the model card.

## 6. Model card template (save in `ml/model_cards/<name>-<version>.md`)

```
Model: ______   Version: ______   Date: ______   Provenance used: api / csv / demo
Purpose and intended use:
Not intended for:
Training data: window, number of creators, number of videos, filters
Features: list with definitions
Target: definition, observation window
Split: dates for train, validation, test
Baseline and results: metrics table (model versus baseline)
Interval coverage (if applicable):
Known limitations: small channels, niches missing, language, seasonality
Fairness and bias notes:
Monitoring plan:
Approved by / date:
```

## 7. Monitoring

- Store each prediction and later the actual value; compute error weekly.
- Drift checks on feature distributions and error; alert when error grows beyond a threshold.
- A bad model version is rolled back by setting the previous version active in the registry (see `rollback.md`).
- Retrain on schedule only if the new model passes the same acceptance rule.

## 8. Improvement tracking and experiments (statistics, not prediction)

- Compare treated content with a control set (untouched content or the channel's own trend) using difference-in-differences or a Bayesian time-series approach.
- Report an observed change with an interval and a caveat. Say "may have contributed", never "caused".
- Require minimum numbers of videos before and after; otherwise show "too little data to measure".
- Many things change at once (topic, season, platform changes): list these confounders in the result.

## 9. Embeddings and text

- Local multilingual model (configured in `environment.md`) for titles, descriptions and comments.
- Used for clustering, similar past videos and comment search; stored in pgvector with the model name.
- Comment text is untrusted input; it is never passed as instructions.

## 10. Consent and privacy for data use

- Per-creator models use the creator's own data only, under the service terms.
- Pooled training requires explicit opt-in, can be withdrawn, and removes the user's future data from new training runs. State plainly whether past trained models are affected.
- Public data use follows platform terms and shows only public information.

## 11. Honest limits (show in the product)

Analytics explain the past and cannot guarantee future results. Small channels have noisy numbers. Platform algorithms change and are not visible to us. Thumbnail features describe images; they do not predict popularity.

