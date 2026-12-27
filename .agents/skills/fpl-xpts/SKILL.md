---
name: fpl-xpts
description: Design, implement or review player xPts models, expected minutes, scoring components and fixture-to-gameweek horizon projections.
---

# fpl-xpts

## Workflow
1. Read PROJECT_BRIEF.md §§4.2–4.5 and season-versioned FPL rules. Define xPts as expected value of the exact season scoring function, not xG/xA or FPL ep_next.
2. Begin transparent position-aware baseline: minutes/availability, goals/assists, conditional clean sheets, DEFCON, bonus, saves and deductions. Use shrinkage and avoid double-counting team and opponent effects.
3. Separate observed xG/xA from forecasts and calibrate FPL assist definition. Handle eligible minutes and nonlinear threshold expectations correctly. Document approximations and missing inputs, do not claim independent simulation allocates bonus properly.
4. Forecast at per-fixture level with player/fixture/season keys, as_of/model_version and component contributions. Aggregate at event level (DGW sum, known blank zero, missing unknown), then requested horizon. Keep future information unavailable at cutoff excluded.
5. Unit-test position weights and boundary cases, 0/59/60 minutes, saves/DEFCON/concession thresholds, DGW/blank and missing/stale forecast. Backtest using fpl-backtest.
6. Hand forecast table and uncertainty semantics to Squad Builder/optimizer, with documented limitations.

## Output
Versioned component forecasts, meaningful breakdown and validated score logic, explicitly labeled assumptions and actual validation.
