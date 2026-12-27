---
name: fpl-web-ui
description: Build or review Streamlit user-facing pages, interactive controls, data tables, visualization, usability and transparent analytic results.
---

# fpl-web-ui

## Workflow
1. Read target feature spec, AGENTS.md and current UI/data/model interfaces. Keep UI separate from statistical and domain logic.
2. Choose clear concise navigation and purposeful controls. All visible filters, horizon selections, player add/remove and scenario actions must work, or explicitly remain unavailable.
3. Show price/data snapshot, forecast cutoff, model version, current season/GW, loading, insufficient data and error states. Clearly label synthetic/sample data and do not invent live values.
4. Squad Builder: price/budget, position/club counts, current forecast horizon per GW, lineup and scenario comparison, missing forecasts and chip semantics. Use responsive readable tables, comparison charts and sensible mobile behavior; avoid visually copying proprietary FPL interface.
5. Keep caching and refresh controlled. Avoid fitting models on each UI rerun and leaking another user's state in deployment.
6. Add relevant smoke tests and user flow checks with synthetic data; review keyboard/contrast/readability, error cases and local runtime.

## Output
Functional distinct UI, screenshots/observations where available, verified interaction and smoke checks, known limitations.
