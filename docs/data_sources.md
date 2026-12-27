# Data sources and contract

## Inspection on 2026-12-27

The public FPL API is read-only in this project. It is not treated as a stable, officially documented developer API. A one-time local inspection at 20:23 UTC returned HTTP 200 from [bootstrap-static](https://fantasy.premierleague.com/api/bootstrap-static/) and [fixtures](https://fantasy.premierleague.com/api/fixtures/). Bootstrap contained 689 players, 20 teams, 38 events and four positions; fixtures contained 380 rows, 160 marked finished. These are point-in-time observations, not invariants. `is_current` identified GW17 and `is_next` GW18.

Selected observed types across all player rows: IDs, team, position and `now_cost` were integers; `expected_goals` and `expected_assists` were numeric strings. `chance_of_playing_next_round` was an integer in 440 rows and null in 249. Across fixtures, event and kickoff were present in this sample, but each score was null in 210 of 380 rows. No duplicate player/fixture IDs or unknown selected team/event references were found. Future responses can differ; null is not zero. A score being present does not alone establish finalization.

One public `element-summary/{id}/` and `event/17/live/` request also returned HTTP 200. Player summary contained `history`, `history_past`, and `fixtures`; live event contained `elements` with `stats` and `explain`. One player is not a coverage or schema guarantee. These endpoints are not ingested by the current increment.

At 21:11 UTC, `event-status/` returned HTTP 200 with two GW17 dates, each with `bonus_added=false` and `points="p"`. In the earlier frozen bootstrap/fixture sample, GW17 had `data_checked=false`; nine fixtures had `finished_provisional=true` while `finished=false`, and one had started without a provisional finish. Treat these as observed values only: the API field semantics are not an official stability guarantee. The accepted but unimplemented finalization and as-of design is in [ADR 0001](decisions/0001-finalization-and-as-of.md).

## Historical source and terms

[vaastav/Fantasy-Premier-League](https://github.com/vaastav/Fantasy-Premier-League) publishes historical CSV files. Its README says weekly updates ended after 2024-25; later updates are periodic. On 2026-12-27 the 2026-27 `merged_gw.csv` was reachable and contained 6,562 rows across GW1–GW10, while the live FPL API identified GW17 as current. It is therefore not a current-season live feed. The repository warns that its `xP` may include post-match information; exclude it by default for pre-deadline modeling. This cannot be repaired merely by assuming retrospective values were known at the deadline.

The repository's [license](https://github.com/vaastav/Fantasy-Premier-League/blob/master/LICENSE) labels the software MIT but states that the data belongs to FPL and Understat. This does not establish a right to republish those data. The FPL terms page was not readable in the inspection tool, so storage, reuse and redistribution conditions remain unverified. Review source conditions and attribution before public use or deployment. An unauthenticated GitHub API directory listing failed certificate validation in one local Python request; no TLS verification was disabled. The historical import is deferred by owner decision.

## Implemented snapshot contract

`python -m fpl_lab.ingestion.snapshot --season YYYY-YY` fetches bootstrap and fixtures with a 20-second timeout and up to three attempts for temporary network errors and HTTP 429/500/502/503/504. It does not authenticate or write to FPL. On success it stores the original JSON bytes under ignored `data/raw/<snapshot-id>/` and five normalized tables under ignored `data/processed/<snapshot-id>/` as Parquet. A manifest records the season, schema version, each source URL and UTC fetch completion time, raw-content SHA-256, completion time and row counts. The two requests occur separately and do not form an atomic upstream snapshot.

The season is supplied by the operator and its format is checked, but its correspondence to the current API season is **not independently verified**. Each normalized table is a snapshot, not historical point-in-time data reconstructed from present-day totals. Snapshot identity is its directory; table records have `season` plus the source ID. Forecast cutoffs and pre-deadline snapshots must be handled explicitly later. Taking a snapshot today cannot reconstruct information available at past deadlines.

| Table | Observation and key within snapshot | Selected fields |
|---|---|---|
| `players` | one current player, `(season, id)` | `web_name`, current `team`, `element_type`, `now_cost` in integer tenths of £m, `status`, optional season-to-date `expected_goals`, `expected_assists`, and availability percentage |
| `teams` | one team, `(season, id)` | `name`, `short_name` |
| `positions` | one FPL position, `(season, id)` | `singular_name_short` |
| `events` | one gameweek, `(season, id)` | `name`, UTC `deadline_time`, `finished`, `data_checked` |
| `fixtures` | one match, `(season, id)` | event, UTC kickoff, home/away team IDs and scores, `finished`, `finished_provisional` |

Player xG/xA are observed cumulative FPL metrics, not predictions. `now_cost` is the current list price, not a manager's selling value or bank. Historical player/team membership, player-fixture observations, future fixture changes, scoring labels, blank/DGW interpretation and forecasts are not yet modeled. Nullable event, kickoff and scores are retained; they must not be interpreted as a known blank or zero.

Validation checks required columns, IDs and duplicates, selected integer types, foreign keys, same-team fixtures, finished matches with missing scores, optional numeric conversion and UTC timestamp parsing. Extra source fields are retained in raw JSON and ignored by these normalized tables. A failed fetch, validation or write does not publish a completed new processed directory or overwrite previous snapshots; incomplete raw/partial files can remain for diagnosis. There is no automatic stale fallback or automated cleanup.

By default a completed snapshot of the same season and schema, no older than 60 minutes, is reused; `--max-age-minutes 0` forces retrieval. Cache reuse checks the manifest and expected files exist, not their contents or upstream freshness. Snapshot timestamps are visible in the manifest; callers must label stale information and handle failures. Cache use alone does not ensure a snapshot was available before a forecast cutoff.

## Player-history import

`python -m fpl_lab.ingestion.player_history --snapshot <completed-snapshot> --interval 1` freezes the baseline roster and fixture reference, then reads `element-summary/{id}/` once per player. At least one second separates request starts, including retry attempts. HTTP 429 stops the run instead of repeatedly retrying; transient network/5xx failures receive bounded retries. The command prints a checkpoint path usable with `--resume <checkpoint> --interval 1`. Run only one process against a checkpoint at a time.

Each successful response is retained as original JSON with a per-player UTC fetch time and content hash under ignored `data/raw/player-history/<run-id>/`. Resume reuses an entry only if its hash, player ID, timestamp and selected schema validate. The baseline roster is frozen; later new players require a new run. On interruption, no completed normalized result is published. Only when every frozen player has a valid checkpoint and the final checks pass is `player_fixture.parquet` published under `data/processed/player-history/<run-id>/` with a manifest. A failed/interrupted final write can leave an ignored `.partial-*` directory.

The row unit is `(season, element, fixture)`; event/round is not a unique match key in a double gameweek. The table contains selected match statistics and xG/xA, plus the per-player fetch time. Team at fixture is derived from the frozen fixture home/away sides and the history's `was_home` flag, with opponent checked against the fixture, rather than from the player's current team. Raw player JSON retains additional fields and `history_past` season aggregates; the normalized table is a selected subset, not a complete multi-season match database.

All player responses are fetched at different times. The import is not an atomic as-of snapshot; a response later in the run can include later FPL corrections. A row is not automatically a finalized training label: check fixture and event finalization, avoid assuming absent history means zero, and retain cutoff-aware source data. The implementation does not automate a weekly schedule, silently fall back to stale output, or guarantee that a retrospectively fetched field was known before a historical deadline.

## Gameweek endpoint coverage — 2026-12-27

Player-history run `20261227T204739Z-f279f370` captured 689/689 players from baseline `20261227T204725Z-53ec0587`: 11,325 distinct player-fixture rows across GW1–GW17. The raw per-player fetches finished between 20:47:39 and 21:01:28 UTC. A separate comparison then fetched each `event/{gw}/live/` response at 21:03–21:04 UTC and compared live player totals with sums of rows in that player's gameweek. Full raw responses and the machine-readable comparison are ignored local files under `data/raw/event-coverage/20261227T204739Z-f279f370/`.

All 11,325 observed player-gameweek cases had a matching live player ID and the same set of fixture IDs in `explain`. For GW1–GW16, all 10,636 player-gameweek cases matched across all eight checked fields: minutes, goals, assists, total points, bonus, xG, xA and xG conceded. In GW17 the 689 cases had nonzero differences: minutes 18, goals 1, assists 1, points 7, bonus 3, xG 3, xA 8 and xG conceded 11; no checked value was missing. These counts overlap and do not imply that different players caused each discrepancy. GW17 was in progress and the sources were fetched at different times, so timing or later corrections are plausible but individual causes were not verified.

In these observations `stats` contains per-player gameweek aggregate xG/xA, while `explain` contained fixture IDs and scoring-related statistics, not xG/xA. It is therefore not established that a gameweek response can recover per-fixture xG/xA in a double gameweek. The baseline fixture schedule had no team with two fixtures in the same event, so a real double gameweek was not verified. A synthetic offline test checks summation and missing-value handling only. Players with no history rows are not proof of a known zero; the comparison does not establish historical pre-deadline availability or finalization.
