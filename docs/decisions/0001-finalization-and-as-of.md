# ADR 0001: Finalization and point-in-time data

- Status: accepted; manual capture, finalization gates and as-of selection implemented; model/backtest integration pending
- Date: 2026-12-27

## Context

FPL fixture completion, gameweek data checks and the availability of an observed value are distinct. A score or player statistic may change after a match. The API is not a stable published contract, and flags are observations rather than proof that later corrections are impossible. Retrospectively fetched histories are not evidence of what was known at an earlier deadline.

On 2026-12-27 the frozen GW17 sample had nine `finished_provisional=true`, `finished=false` fixtures, one started but not provisionally finished fixture, and `data_checked=false` for the event. A later `event-status/` response reported `bonus_added=false` and `points="p"` for both listed GW17 dates. This is a sample, not a universal definition of these flags. FPL's [GW38 announcement](https://www.premierleague.com/en/news/4659732) illustrates that points and match statistics can remain under review after full time.

## Owner decisions

1. The first official backtest uses a conservative eligibility gate: a fixture must report `finished=true` with both scores present and non-negative, and its linked gameweek must report `finished=true` and `data_checked=true`. The event-finished check treats contradictory or missing status as unknown/ineligible. This is an application policy, not a claim that FPL guarantees no later revisions. `finished_provisional` and `event-status` are retained as additional observations; neither alone establishes eligibility. A missing event assignment cannot pass the gameweek gate.
2. Strict backtest inputs must come from complete, verifiably recorded pre-deadline snapshots. Do not backfill missing past prices, availability, fixture assignment or other pre-deadline features from a later response. Missing coverage remains missing and affected predictions are excluded or explicitly incomplete. Historical approximations are not part of this strict result.

## Implementation contract

Manual sealing, integrity checks, conservative FPL-points eligibility and point-in-time selection are implemented. The model-specific feature pipeline, forecasting, end-to-end backtesting and automated collection remain unimplemented.

- Store immutable versions of observed raw responses, normalized records and manifests, with source, season, keys, UTC fetch start/completion and recording time, schema and transformation version, content hash, and coverage/errors. Keep previous versions when corrections arrive. A recording time is a conservative upper bound on when our system observed a source state, not the exact time FPL finalized or published it.
- The latest permissible cutoff for GW `g` is its actual FPL deadline `T_g`; for a forecast made earlier, use the earlier forecast creation time as its effective cutoff. For every required source and item, use only a complete snapshot recorded by that effective cutoff whose actual source fetches also completed by it. Record the selected snapshot IDs, deadline version, feature and model versions and forecast time. If required source coverage is incomplete or a snapshot finishes after the cutoff, do not claim a complete strict prediction.
- Track changes to deadlines and fixture-event assignments as observations with timestamps. The schedule available at the cutoff drives that forecast; a later postponement or reassignment must not be inserted into earlier features. Handle blanks, double gameweeks and null/unassigned fixtures explicitly.
- Separate result labels from prediction inputs. To train at a later cutoff, a result or FPL-points label must have passed the appropriate gate **and have been observed by that training cutoff**. A final evaluation may use a later eligible label version, but the evaluation must pin and report its observation time and version. If a checked result is subsequently corrected, append a new version; never silently rewrite an earlier evaluation.
- Match-score modeling and FPL scoring have different targets. A checked FPL gameweek is the agreed conservative gate for official FPL-points evaluation; a match-score training policy can later use a separately justified result gate, but still requires as-of evidence. Do not automatically equate FPL event status with a formal guarantee about all provider statistics.
- A historical source may contain reliable match outcomes but still lack point-in-time snapshots of prices, status or fixture information. Restrict strict backtesting to cutoffs for which required inputs and training-label timing can be evidenced; report exclusions, coverage and first usable deadline. Do not treat the current historical import as an archive of past available inputs.

## Collection and operational choices still open

Capture manually using explicit commands and manifests; automation has not been configured or approved. The currently implemented capture binds a history import to the same frozen bootstrap/fixture snapshot used for its roster and fixture reference. A later compact refresh cannot be substituted into that existing history run: collect a matching new history run or design and validate a separate compatibility policy. At one request start per second, roughly 691 histories alone take at least 11.5 minutes before network or retry delays; starting only a few minutes before a deadline cannot guarantee full coverage. Decide the buffer, fallback for a missed capture, retention and any scheduler/hosting after measuring the real workflow. A partial batch may be preserved for diagnosis but must not be labelled complete.

`manual_capture` seals a complete batch, verifies source/raw consistency and generates versioned eligibility labels. `check_capture` requires a checked post-deadline evidence record before claiming strict retrospective timing eligibility; `latest_labels` enforces a supplied as-of cutoff and selects one whole source version. `strict_inputs` calls the check, removes fixture-score columns and filters player-fixture histories to eligible rows. `provisional_inputs` supports live pre-deadline inputs with the deadline explicitly unconfirmed; its results need a later strict deadline check. Neither proves a forecast was produced at the supplied time. Model code must call these safeguards and validate its own additional required fields; observed season-to-date player metrics can still include provisional matches. The current `player_fixture.parquet` still includes rows from in-progress events and is not itself a finalized-label table. Local timestamps are based on the machine clock, not a trusted external timestamp service.

## Required acceptance tests

- A score with `finished=false`, a missing score, an unknown event, `data_checked=false`, or missing status is not eligible for official FPL-points evaluation.
- When a score or flag is corrected after a cutoff, the earlier training view remains unchanged and a later evaluation explicitly selects its label version.
- A source/item or complete batch observed after the deadline cannot enter strict features; a missing pre-deadline snapshot must not be reconstructed from a later one.
- Distinguish forecast cutoff from evaluation time and training cutoff; protect against future labels entering training or hyperparameter tuning.
- Test postponed fixtures, unassigned events, blanks, double gameweeks, changed deadlines, partial imports, missing values and per-player fetches that straddle a deadline.
- Report snapshot coverage and excluded forecasts alongside comparisons, and compare competing models on the same eligible time splits.
