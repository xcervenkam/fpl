---
name: fpl-optimizer
description: Build or review constrained lineup, captain, squad, transfer and chip optimization using verified xPts forecasts and FPL rules.
---

# fpl-optimizer

## Workflow
1. Read docs/features/squad_builder.md, PROJECT_BRIEF.md §4.7 and the season rules. Confirm price units, bank, actual sale values and free transfers/chip state. Keep manual builder independent from solver.
2. Formalize objective and constraints before coding. Binary variables for squad/player start/captain; squad position/club caps, legal formation, budget, unique membership and transfer state. Use an explicit forecast cutoff and event horizon.
3. Solve deterministic expected points baseline first; state how captain and bench/autosub are approximated. Later introduce uncertainty and multi-stage transfer dynamics only when justified.
4. Free Hit is temporary for target event; Wildcard creates a persistent squad; normal transfer hits and saved transfers require exact verified current rules. Don't accidentally optimize 15-player gross xPts as actual score.
5. Test solvable toy instances, infeasible constraints, exact budget/price integers, blank/DGW, transfer cost and restoration. Verify constraints independently from solver. Present alternatives if infeasible.
6. Compare objective with baselines, report solver status, optimality gap/runtime where available, assumptions and actionable user suggestions.

## Output
Mathematical formulation, solver implementation, feasibility checks and transparent suggestions; never execute account changes.
