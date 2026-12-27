---
name: fpl-fixture-model
description: Specify, fit or extend football score models: independent two-Poisson, Dixon-Coles, team strength, clean sheet probabilities and fixture difficulty.
---

# fpl-fixture-model

## Workflow
1. Read PROJECT_BRIEF.md §4.1, docs/models/ and verified fixture contract. Define training cutoff and target (unique finished matches).
2. Start with league-mean baseline; specify log-link for home/away intensities, attack/defence signs, home advantage, identifiability constraints, estimation and treatment of promoted teams.
3. Fit only pre-cutoff results. Check parameter identifiability, convergence, intervals, sparse effects, and sensible predictions. Do not confuse the independent two-Poisson model with Efron's double-Poisson distribution.
4. Derive joint scoreline PMF, expected scores, 1/X/2, clean sheet probabilities. Explicitly handle probability grid tails. Add toy tests such as symmetry, PMF mass and nonnegative rates.
5. Use fpl-backtest for chronological validation and compare against simple baselines. Diagnose poor calibration; discuss extensions only if warranted.
6. Update model card: equations, assumptions, estimation, data, diagnostics, metrics, limitations and model version.

## Output
Reproducible model spec and fit, validation not just in-sample fit, interpretable forecasts and honest failure modes.
