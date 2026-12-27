---
name: fpl-squad-builder
description: Implement or review manual hypothetical FPL squads, current prices/budgets, custom gameweek horizon, lineup, scenario comparisons, Free Hit or Wildcard behavior.
---

# fpl-squad-builder

## Workflow
1. Read docs/features/squad_builder.md and PROJECT_BRIEF.md §4.6. Verify current season squad/chip rules and confirm actual-team sale value/bank where absent.
2. Specify UI-neutral scenario state. Distinguish current snapshot purchase cost from personal sale value, use integer tenths, retain prices/source timestamps, and allow user-entered budget.
3. Build pure roster/lineup validators first: position, 15-player uniqueness, club cap, legal XI, captain/vice, budget, partial editing vs complete feasibility. Never change live FPL account.
4. Support user-selected starting event and x from 1 to remaining known events. Consume fixture/GW xPts contract without treating missing as zero. Show per-GW totals and selected horizon. Distinguish gross 15-player depth metric from XI plus captain expected scoring.
5. Implement scenario transition semantics: Free Hit only target GW then restore persistent baseline; Wildcard squad persists across later selected GWs under explicit transfer assumptions. Compare named scenarios against a common baseline, forecast cutoff and model version.
6. Build save/duplicate/import/export and UI feedback after pure domain tests. Snapshot freshness and unavailable forecast inputs must be visible. Use fpl-web-ui for presentation.
7. Test exact budget boundary, duplicate/club/position quotas, blank/DGW, horizon end, captain, stale/missing forecast, Free Hit restoration and Wildcard persistence.

## Output
Manual usable planner independent of mathematical optimizer, assumptions visible, tested scenario calculations and recorded limitations.
