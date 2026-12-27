# Data sources and contract

Status: initial design. API schemas are not yet inspected in the implementation environment.

| Source | Purpose |
|---|---|
| https://fantasy.premierleague.com/api/bootstrap-static/ | players, clubs, events, current price, statuses |
| https://fantasy.premierleague.com/api/fixtures/ | fixture metadata and results |
| API element-summary/{id}/ | player match histories |
| API event/{gw}/live/ | specific gameweek performance |
| API entry/{id}/, entry/{id}/history/, entry/{id}/event/{gw}/picks/ | optional publicly visible manager data |
| https://github.com/vaastav/Fantasy-Premier-League | historical season match-level FPL tables |

Read detailed requirements in PROJECT_BRIEF.md §3. Inspect real sample responses and record the observed schema, status, missing values, license/terms and date before designing the normalized tables. Keep current prices as integer tenths of £m; only divide for display. Retrospectively collected xP can leak future information. Preserve raw snapshots as-of and time-based cutoffs. No sample records or API responses in this starter are claimed to be live.
