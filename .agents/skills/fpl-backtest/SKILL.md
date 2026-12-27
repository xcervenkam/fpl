---
name: fpl-backtest
description: Perform or review temporal model evaluation, leakage prevention, rolling-origin backtesting, baseline comparisons, calibration and diagnostics.
---

# fpl-backtest

## Workflow
1. Read relevant model card and PROJECT_BRIEF.md §4.5. Define target, prediction cutoff, horizon, sample unit, data available at cutoff, rules season and holdout.
2. Use rolling-origin/expanding-window evaluation with training/validation/final holdout. Construct features as-of deadline; no final season aggregates, post-match xP, retrospectively updated price/status or later matches in same horizon.
3. Check missingness and historical snapshot coverage; do not present retrospectively unavailable features as valid. Add programmatic cutoff/leakage checks.
4. Compare simple baselines and proposed model on same time splits. Team: count log-score, calibration and Brier/log loss for events; player: MAE/RMSE, bias/calibration, rank/decision quality, subgroup breakdown. Distinguish forecast means from predictive distributions.
5. Report uncertainty, sample sizes, date range, model tuning and final holdout results; don't infer improvements from cherry-picked periods. Validate chip/scenario assumptions with equal horizons.
6. Record model/data versions, commands, reproducibility artifacts and limitations. Recommend whether to adopt or reject complexity.

## Output
Reproducible honest report; no fabricated metrics, no data leakage, no claim of improvement without evidence.
