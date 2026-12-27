# Feature specification — Squad Builder, custom horizon and chip planning

Status: planned; no live builder or xPts model implemented yet. See PROJECT_BRIEF.md §4.6.

## User flow

1. Select new squad, duplicate a local scenario, or import last available actual team.
2. Enter a total hypothetical budget or confirm bank and actual selling prices for a real-team scenario. Show price freshness and affordability provenance.
3. Filter/search current FPL players by position, team, price, projected minutes, xPts horizon, points per £m or fixture schedule. Add, replace, pin or remove players. No recommendations masquerading as verified predictions if none are available.
4. Choose start GW and x (default 5, bounded by actual remaining known gameweeks). Show individual GW columns and total for each player. Display optional per-gameweek fixtures / DGW counts.
5. Assemble squad 15, with visible position counts, club constraints, remaining money, valid/partial status. Choose XI, captain, vice-captain and bench for each GW with validation.
6. View the x-GW trajectory and compare named scenarios with common model/data snapshot. Save locally; export/import JSON without login or account changes.
7. For Free Hit, choose the target event (temporary replacements for that one GW only); for Wildcard, use chosen new squad across later events, unless explicit further transfers are planned.
8. Compare against original squad or another user scenario, including approximate XI + captain score, 15-player depth proxy, incremental gain, and applicable explicit transfer costs.

## Suggested layout

- Header: price update timestamp, forecast cutoff/model version, starting GW selector, horizon x, scenario type and baseline selector.
- Main: player search table (price, club, position, statuses, per-GW prediction, total) with selection controls.
- Squad pane: selected players grouped by position, change/remove, total allocated cost, bank/remaining budget and constraint feedback.
- Lineup/forecast pane: per-event lineup and captain selector, xPts breakdown, explicit blank/DGW and forecast completeness.
- Compare: per-event and cumulative projected-score curves; scenario vs baseline; total squad depth clearly separate from projected actual scoring.
- Save/duplicate local scenario. No write-back to FPL.

## Required contracts

**PlayerPrice** — season, player_id, snapshot_as_of, now_cost_tenths, source. User-specific buy/sell values are separate and have explicit provenance. Use integer arithmetic.

**Forecast** — season, player_id, fixture_id, event_id, forecast_as_of, model_version, xPts and optional component values/uncertainty. Horizon aggregation includes all scheduled fixtures. Known blanks are zero; missing fixture predictions or assignment are incomplete/unknown, not zero.

**Scenario** — schema_version, scenario_id, name, selected player IDs, initial/persistent squad (when applicable), squad/lineup/captain assignments, optional bank and selling-price overrides, event horizon/start, strategy type (hypothetical/regular-transfer/free-hit/wildcard), target chip GW, baseline ID, cost and price provenance, model/data version, created/updated_at, and explicit transition assumptions. Design migration for future version changes.

## Formulas and scenarios

Define per-player, per-event mean m(i,g) = sum of fixture means in event g, and horizon mean M(i) = sum m(i,g) over selected events. Expected deterministic XI scoring = sum over selected starters + extra captain m(c,g) (without vice/autosub fallback unless modeled). Total 15-player mean is a squad depth metric, not points expected to count.

Free Hit: only the selected target event uses the temporary squad. After it, original persistent squad applies under explicitly stated assumptions. If target is beyond next GW, baseline applies before it too. Free Hit one-week delta can be reported separately from the hypothetical horizon delta.

Wildcard: chosen squad persists from target event across remaining planned horizon; clarify how subsequent transfers are handled. For a fair comparison, baseline must use the same forecast data, horizon, rules and subsequent transfer assumptions. Changing prices over horizon is not forecast unless separately validated. Actual sell values, bank, and chip availability require confirmation where unavailable in public data.

## Test matrix

- Zero, negative and out-of-range horizon; starting GW not exposed; end-of-season boundary.
- Unique player IDs, valid club and position quotas, partial selections, legal formations, bench/captain/vice eligibility.
- Budget exactly affordable, 0.1 over, personal selling vs purchase price, missing price; integer arithmetic.
- Known blank, DGW, suspended or injured player, missing forecast vs zero, fixture rescheduling and stale snapshots.
- 15-player depth different from XI plus captain; captain GW extra only once on full event sum.
- Free Hit target only and restoration; Wildcard persists; baseline comparison uses same cutoff and event window.
- Local save/load and schema compatibility; no network writes to FPL.

Before implementation verify current FPL rules and chip mechanics:
https://fantasy.premierleague.com/en/help
https://fantasy.premierleague.com/help/faqs
