# Data sources and contract

## Inspection on 2026-12-27

The public FPL API is read-only in this project. It is not treated as a stable, officially documented developer API. A one-time local inspection at 20:23 UTC returned HTTP 200 from [bootstrap-static](https://fantasy.premierleague.com/api/bootstrap-static/) and [fixtures](https://fantasy.premierleague.com/api/fixtures/). Bootstrap contained 689 players, 20 teams, 38 events and four positions; fixtures contained 380 rows, 160 marked finished. These are point-in-time observations, not invariants. `is_current` identified GW17 and `is_next` GW18.

Selected observed types across all player rows: IDs, team, position and `now_cost` were integers; `expected_goals` and `expected_assists` were numeric strings. `chance_of_playing_next_round` was an integer in 440 rows and null in 249. Across fixtures, event and kickoff were present in this sample, but each score was null in 210 of 380 rows. No duplicate player/fixture IDs or unknown selected team/event references were found. Future responses can differ; null is not zero. A score being present does not alone establish finalization.

One public `element-summary/{id}/` and `event/17/live/` request also returned HTTP 200. Player summary contained `history`, `history_past`, and `fixtures`; live event contained `elements` with `stats` and `explain`. One player is not a coverage or schema guarantee. These endpoints are not ingested by the current increment.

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
