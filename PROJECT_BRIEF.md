# FPL Analytics Lab — Project Brief

**Status:** Expanded design with repository starter scaffold (including manual Squad Builder and shared skills)  
**Reference date:** 2026-12-27  
**Owner:** Student of applied mathematics, trainee data analyst in banking, active Fantasy Premier League player

## 1. Vision and collaboration

Build an original web application to support playing Fantasy Premier League (FPL). It should be a practical decision-support application and a statistically defensible personal analytics project, not merely a dashboard displaying existing statistics.

The owner wants to develop iteratively with Codex, with the option to switch to Google Antigravity when necessary. Both agents should use the same local Git repository, project documentation, environment, test suite and shared root AGENTS.md. Do not rely on the conversation of either tool for persistent context.

The owner understands applied mathematics/statistics, has experience with R, but is not a professional IT developer. Explain key IT concepts and decisions in Czech, at a high level, and discuss important mathematical modeling choices with the owner. The mathematical rigor, interpretability, reproducibility and real predictive validation of the models are more important than cosmetic features or novel ML methods.

Keep repository documentation, including the README, in English. The application should support switching between Czech and English; this is a future UI requirement, not a claim that localization is already implemented. Continue communicating with the owner in Czech.

The owner is interested in a two-Poisson model for football scores and methods transferable from statistical work on their thesis. Do not claim to know the exact contents of the thesis unless the owner supplies it.

## 2. Product vision

Develop these modules in stages (not all at once):

1. **Overview:** upcoming gameweek, latest available data, historical statistics, top projected players, fixtures, model version and update status.
2. **Player Analytics:** player comparison, match history, per-90 metrics, rolling form with sensible shrinkage, raw points vs expected values, xPts breakdown, future fixture projections and uncertainty; filters for position, club, price and minutes.
3. **Fixture Analytics:** team attacking/defensive ratings, expected score, scoreline distribution, 1/X/2 probabilities, clean sheet probabilities and own continuous fixture difficulty indicator.
4. **My Team:** optional FPL manager ID, last publicly accessible squad, points and ranking history, upcoming projected points, line-up, captain/vice-captain and transfer suggestions. The owner's FPL ID can be entered locally; keep it configurable and do not commit personal settings, including the actual manager ID, into a public repo.
5. **Squad Builder:** manually build and save hypothetical 15-player squads using current player prices and live budget accounting; compare player, lineup and squad xPts across a user-selected number of future gameweeks; evaluate Free Hit and Wildcard scenarios separately. This is a planning sandbox independent of the actual FPL account.
6. **Squad Optimizer:** optimal starting XI, captain, wildcard squad and eventually multi-gameweek transfer planning with realistic FPL constraints. The manual builder works without an optimizer and may consume optimizer suggestions later.
7. **Model Lab:** methodology and diagnostics, baselines, time-based backtests, calibration and performance metrics; explain the known limitations of predictions.

The UI must clearly distinguish observations, model predictions, forecasts with unknown inputs, demo values and stale data. Show a data freshness timestamp, forecast cutoff, season/gameweek, model version and source attribution. Do not use the official FPL branding in a way that suggests endorsement.

### MVP

- Load and validate current player/team/fixture data.
- Display sortable player statistics and fixture list.
- Train and validate an independent two-Poisson football score baseline.
- Generate a simple transparent player xPts baseline for the next gameweek and an adjustable future horizon (e.g. 4–6 gameweeks), including component-level breakdown and a documented set of approximations.
- Add a manual Squad Builder once player forecasts exist: real current price snapshot, user-adjustable budget and starting gameweek/horizon, FPL squad validation, lineup per GW, and comparison of saved scenarios. Start without automated transfer optimization.
- Compare the xPts baseline to simple benchmarks on a time-ordered holdout; show meaningful diagnostic results.
- Run locally from a documented command with tests, Git, and CI.

Do not implement every advanced forecasting submodel, optimizer, cloud deployment or polished design before proving the data pipeline and baseline work.

## 3. Data acquisition

### 3.1 Primary source

FPL public read endpoints (used by the official site, but not a guaranteed stable documented public developer API):

Base URL: https://fantasy.premierleague.com/api/

| Endpoint | Intended use |
|---|---|
| bootstrap-static/ | Current season elements, teams, events, element_types; player metadata, prices, position, current cumulative stats, injuries/status, ownership, ep_this and ep_next where available |
| fixtures/ | Fixture ID, teams, kickoff date/time, event/gameweek, final scores, match status and fixture difficulty fields |
| fixtures/?event={gw} | Optional gameweek filter |
| element-summary/{player_id}/ | Match-by-match player history, upcoming fixtures and previous-season summaries |
| event/{gw}/live/ | Match/gameweek scoring/statistics and explanations where available |
| entry/{team_id}/ | Public manager information including ranking and points |
| entry/{team_id}/history/ | Public manager gameweek history and chip history where available |
| entry/{team_id}/event/{gw}/picks/ | Squad and captaincy as exposed after the relevant deadline |
| leagues-classic/{league_id}/standings/ | Optional public mini-league standings, subject to league access |

At implementation time, actually fetch sample responses; inspect types, nulls, pagination, status codes, gameweek lifecycle and coverage. Do not assume the previous schema or every optional endpoint is accessible. Use only public read data, respect service terms, reasonable request frequency, caching, and retry/backoff. Do not request FPL credentials or use private endpoints to change a team.

### 3.2 Historical data

- https://github.com/vaastav/Fantasy-Premier-League — historical FPL datasets with per-match/gameweek data. Inspect the repository's current list of seasons, data dictionary, updates, missing fields, license/attribution, and errata.
- Example historical path: https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2025-26/gws/merged_gw.csv (verify at runtime).
- The repository contains current 2026-27 season gameweek data (at least GW1 verified from the published repository); verify latest available GW, file structure and completeness before using.
- The xP column in that dataset may be updated after the gameweek and cause substantial lookahead bias. Do not use same-gameweek xP as a pre-deadline input; exclude it by default. A comparison against FPL's own expected points requires genuinely pre-deadline snapshots.
- For multi-season team score data, use verified FPL historic fixture tables or another lawfully available reproducible dataset. Avoid counting each match repeatedly because it appears in multiple players' history.
- Optional independent source candidates (if genuinely necessary): football-data.co.uk for results, or a separately verified football analytics provider for richer events. Do not depend on scraped or paid data until suitability, access and terms are evaluated.

### 3.3 Required variables and semantics

Player/match: player ID, team at time of fixture, opponent, position at that time, home/away, start, minutes, goals, assists, expected_goals, expected_assists, expected_goals_conceded, goals_conceded, defensive_contribution, tackles, recoveries, clearances_blocks_interceptions, clean_sheets, saves, penalties_saved, penalties_missed, own_goals, yellow_cards, red_cards, bps, bonus, total_points, price, player availability and timestamp (where available).

Fixture: season, fixture ID, gameweek, kickoff time (UTC), home and away teams, status, final goals, available market or strength indicators (optional). Team-level historical xG may be aggregated from unique player-match observations if coverage is adequate; document what it includes/excludes.

FPL API field names, types and season codes are not immutable. Keep a data dictionary. Convert numeric strings explicitly, express prices in consistent units (current FPL now_cost / 10 gives displayed millions), preserve legitimate zeros and distinguish unavailable data from zero. Keep stable keys within seasons: (season, player_id), (season, fixture_id), (season, player_id, fixture_id). Do not join player histories on display names; IDs and player codes must be checked before joining across seasons. Team membership can change.

### 3.4 Data layers, snapshots and reproducibility

- Raw responses: preserve source and fetched_at timestamp locally (do not commit large datasets or unlicensed raw responses).
- Normalized validated tables: players, teams, fixtures, events/gameweeks, player-fixture observations, manager picks where requested.
- Features: build from information strictly available before forecast cutoff. Save dataset/version/hash and timestamps.
- Forecasts: season, forecast_as_of, fixture_id, player_id, model_version, expected component values, total xPts, optional uncertainty and assumptions.
- Predicted data and evaluation: persist enough metadata to reproduce model version, training dates and forecast evaluation. Development should work with synthetic or properly licensed sample data when network is unavailable.
- Use the FPL deadline for retrospective gameweek predictions, not just kickoff times. Live projections can be refreshed but must be labeled as a new forecast with timestamp. Historical snapshot availability limits which features we can validly backtest.
- Retrieve only completed fixtures for labels (scores may change before finalization). Account for fixture rescheduling, blanks and double gameweeks; generate forecasts per fixture and aggregate to events.
- Use one consistent season-aware config rather than hard-coding current gameweek values.
- Before publishing an app, verify source conditions for stored data, attribution, redistribution and refresh frequency.

## 4. Mathematical-statistical modeling

### 4.1 Team score model: two independent Poisson variables

For fixture between home team h and away team a, start with

`Y_h | X ~ Poisson(lambda_h)` and `Y_a | X ~ Poisson(lambda_a)`,

conditionally independent given the model parameters and covariates.

A log-linear model can use:

`log(lambda_h) = mu + H + attack_h - defence_a`  
`log(lambda_a) = mu + attack_a - defence_h`

Here H represents home advantage, and greater defence means lower opponent scoring intensity. Constrain team attack and defence parameters for identifiability (e.g. sum-to-zero), estimate by maximum likelihood, and consider shrinkage/regularization, recency weighting or season hierarchy for newly promoted teams and sparse histories. Fit solely on pre-cutoff results. Compare a league-average baseline first.

Compute the joint scoreline PMF as the product of the two marginal Poisson PMFs. Derive:

- predicted means lambda_h, lambda_a;
- win/draw/loss probabilities by summing scoreline cells;
- home clean sheet probability exp(-lambda_a), away clean sheet probability exp(-lambda_h);
- expected goals scored/conceded per team, own fixture rating for attacking and defensive potential;
- optional full scoreline matrix and tail mass. Truncated numerical grids must not silently lose meaningful probability mass.

This is a **two-Poisson football score model**, not necessarily the Efron double-Poisson distribution (a different over/underdispersion model). If the owner means a different specification, clarify before fitting. Examine zeros, empirical variance, residuals, score calibration, low-score dependence, covariate stability and relative out-of-sample performance. Only introduce Dixon–Coles correction, bivariate Poisson, dynamic team effects, xG covariates, and negative-binomial alternatives if warranted.

Recommended methodological references to retrieve and cite accurately in model documentation: Maher (1982), *Modelling association football scores*; Dixon & Coles (1997), *Modelling Association Football Scores and Inefficiencies in the Football Betting Market*.

### 4.2 Player xPts: score expectation, not a black-box ranking

For a player i and fixture f, xPts is E[S_if | information known at cutoff]. A transparent decomposition uses linearity of expectation:

- Appearance: P(1–59 min) + 2 P(60+ eligible min).
- Goals: position-specific goal score times E[goals].
- Assists: 3 times E[FPL assists].
- Clean sheet: position weight times P(eligible 60+ min and no credited goals conceded).
- Defensive contributions: expected scoring based on season-specific thresholds (in the verified 2026/27 rules: DEF at least 10 and MID/FWD at least 12 qualifying contributions earn 2 points).
- Expected bonus: E[B], B in {0,1,2,3}.
- Goalkeeper saves: E[floor(Saves / 3)] and penalty-save points.
- Deductions: expected yellow/red cards, own goals, penalty misses and relevant conceded-goal deductions (GK/DEF -E[floor(GoalsConceded / 2)]) according to exact applicable scoring rules.

Do not equate P(CS) for a team over 90 min with the player's eligible clean sheet probability without an explicit approximation. Minutes and scoring events are dependent; use conditional modeling and integrate over minutes where feasible. FPL clean sheet rules and concession accounting require attention to when a player leaves the pitch and relevant card rules. Standard expected-assists xA is not necessarily the expected number of FPL assists; calibrate that relationship.

Reference rules: https://www.premierleague.com/en/news/2174909/fpl-basics-scoring and https://fantasy.premierleague.com/en/help  
Verify complete rules for each season and encode them in tested season configuration (including changes in scoring, assist definitions and squad/chip rules).

### 4.3 Baseline player forecasts

Work from simple interpretable models first:

- Appearance: empirical/shrunk recent starting and 60+ rates, plus known injury/suspension/status indicators. In baseline, explicitly estimate probabilities of 0, 1–59 and >=60 minutes; model expected minutes separately.
- Goals: historical/shrunk xG rates per 90 adjusted by player role and projected minutes; adjust with team score forecast/opponent and home advantage. One reasonable model allocates a team's scoring intensity with player-specific scoring shares that respect squad availability and playing time, with residual team/own-goal share. Avoid naive double counting of team strength, home advantage and opponent adjustments.
- Assists: analogous calibrated xA/FPL-assist model.
- Clean sheets: baseline using team intensity and playing-time eligibility; later integrate in-pitch concession exposure.
- DEFCON: historical count rates with minutes exposure; estimate exceedance probabilities using Poisson or negative binomial only where diagnostics support it.
- Bonus: start with a transparent shrunk position/player-specific empirical baseline, considering minutes. Later fit ordinal or event-driven model. Bonus is relative within a fixture, so independent player-level bonus simulations do not enforce its allocation.
- Saves/cards/other deductions: simple position-aware estimates based on history, with shrinkage. Do not pretend unavailable inputs are precisely forecasted.
- Apply contract and status validation; avoid giving unavailable players full-match rates.

Baseline approximation and limitations should be visible. Separate executable model logic from feature engineering and FPL scoring.

### 4.4 Candidate advanced models (only after validated baseline)

| Component | Candidate methods |
|---|---|
| Availability / playing time | logistic or multinomial/hurdle model; conditional minute distribution |
| Goals / assists | Poisson GLM or hierarchical GLMM with minutes offset and team/player effects, conditional on appearance |
| Player DEFCON counts | Poisson/negative binomial GLM/GLMM with minutes exposure and role/opponent effects |
| Team scores | Dixon–Coles, bivariate Poisson, time-decay, dynamic or hierarchical effects |
| Bonus | ordinal regression or match-level event/BPS simulation |
| Forecast uncertainty | analytic expectations where possible; predictive distribution/Monte Carlo for nonlinear rules, joint outcomes and optimization |
| Squad planning | mixed-integer linear programming; later scenario/risk-aware models |

If mixed effects are proposed, specify exactly which grouping effects, how to handle new players/teams, and estimate variance/dispersion; do not invoke GLMM as a buzzword. A simple model may perform better.

### 4.5 Evaluation and backtesting

- Define each target and forecast cutoff. Use rolling-origin/expanding-window evaluation; never random row splitting. Separate training, model selection/validation and final time-based holdout.
- Construct feature values from pre-cutoff history ONLY. Never use final season aggregates for historical predictions, same-GW target statistics, future injuries, post-match prices/form/expected points or other retrospectively updated values. Guard with automated leakage tests.
- Prevent leakage across double gameweeks and fixtures within a deadline horizon; avoid learning from a later match in the same forecast window unless the forecast is explicitly reissued.
- Baselines: league-level score means, estimated home advantage, positional or shrunk player points-per-game/points-per-90 adjusted for minutes, and FPL ep_next only if pre-deadline snapshots exist and target matches.
- Team model: out-of-sample goal log-likelihood/log score, MAE, Brier/log loss for clean sheets and 1/X/2 probabilities, reliability/calibration plots, count calibration, performance by season and match type.
- xPts model: MAE/RMSE, mean prediction bias, calibration of forecast bins, ranking metrics with documented definitions (rank correlation, top-k performance), error by position/minutes, and relevant decision quality. Expected points are a forecast mean, not a promise of exact realized points.
- Assessment on genuinely future games: avoid claiming a model has improved if backtests are unstable or poor. Report sample sizes, date range, limitations and uncertainty; report both overall and position-specific results.
- Document changes to scoring rules, available data and season shifts; when transferring models across seasons, rebuild scoring targets or restrict evaluation to comparable rules.

### 4.6 Manual Squad Builder and scenario planner (first-class product feature)

This is a user-driven experimentation tool even before a mathematical optimizer exists.

**Player selection and state**
- Allow building from scratch, copying a saved alternative or importing the last publicly visible squad as a baseline. Add, replace, remove and lock players. Filter by current price, position, club, horizon xPts, xPts per unit of budget, minutes/status and fixture difficulty.
- Use current `now_cost` from the official FPL data snapshot (integer tenths of £m for budget arithmetic). Display price freshness and stale data state; do not imply real-time prices when cached. Do not conflate current purchase/list price with personal selling price or bank balance. For hypothetical-from-scratch planning allow user-set budget (e.g. £100m), not a universal hardcoded £100m for an existing team. For actual-team, Wildcard or Free Hit affordability, use confirmed sale values, retained players, bank and applicable season rules; if unknown allow manual input and explicitly label provisional feasibility.
- Enforce or visibly warn on invalid roster count, position quotas, max players per club, duplicate player IDs, total spending and lineup/captain eligibility using season-versioned rules. Partial squads are allowed while editing but never described as valid complete squads. Show budget remaining, per-position counts and club limits. Captains and bench order are scenario-specific; no write to FPL.
- Store named, user-owned scenarios locally, with source price snapshot, model version, starting GW, horizon, strategy type and selected players. Support duplicate/compare/export-import (e.g. JSON); a stale saved snapshot requires clear refresh or preserve-as-of choice. Avoid global multi-user shared mutable state on deployment.

**Forecast horizon and outputs**
- Let the user select an upcoming starting event and integer x (e.g. default 5, 1 through the number of remaining known gameweeks). Show explicit GW columns, opponent and H/A, price, per-GW xPts, and sum over selected gameweeks. Set sensible max based on actual season schedule, do not hardcode a 4–6 GW ceiling.
- Per-player xPts in a GW = sum of all the player's eligible fixture predictions assigned to that GW; cumulative horizon xPts = sum across the chosen GW sequence. Blank GW is known zero; unknown fixture assignment/data, missing forecast, and unavailable model are distinct from zero and must be marked incomplete. DGW sums both matches; do not average.
- For each GW, allow a legal manual starting XI/captain/vice-captain and bench order. Compare gross 15-player xPts (squad depth proxy, NOT expected FPL scoring) with projected eligible XI + captain extra and any explicitly modeled chip/autosub or vice-captain fallback rules. A deterministic baseline sums starter xPts plus captain extra once per GW; if autosub/vice dependency is not modeled, label approximation. Later estimate scenario expected score from joint predictive distributions where feasible.
- Per-GW projected score, total horizon score, average per GW, cost, remaining budget, and incremental score against a common baseline. Do not assume horizon xPts is additive uncertainty; covariance matters for variance or risk comparisons.
- Provide table and clear cumulative curve for scenario A vs B; separate price snapshot/forecast cutoff. Show assumptions for distant minutes, availability and fixtures; models get less reliable further ahead. Missing forecasts must not be silently treated as 0 or included in a false complete total.

**Free Hit versus Wildcard**
- Free Hit: select a target GW, evaluate temporary squad for that GW ONLY (including all fixtures in it), then restore the original persistent squad from the next GW. If showing an x-GW trajectory, use Free Hit squad only at the target, original/explicitly planned squad otherwise. Compare 1-GW gain and combined horizon delta under identical assumptions. Respect season-specific budget/restoration and chip constraints; no actual transfer action.
- Wildcard: selected squad persists across chosen future gameweeks; show lineups and per-GW points under an explicit no-further-transfers baseline or user-provided subsequent transfers. Compare incremental benefit over x GWs against a baseline with equivalent assumptions, not merely the 15-player total.
- Regular transfer scenarios: later support confirmed transfer allowance/budget, net xPts gain after point hits and explicit transfer plans. Do not assign arbitrary future price changes; prices are current snapshot unless a separate validated price forecast exists.
- Include manually assembled scenarios A/B, optional actual team baseline, and capacity to hand off a selected scenario to optimization later. Feature priority: manual builder after basic xPts, before advanced automated optimizer.

Acceptance checks: valid/invalid formations, exact budget in tenths, duplicate/club/position checks, partial squads, optional sale prices vs list purchase prices, missing forecasts, horizon boundary, DGW and blank GW, captain accounting, Free Hit temporary restoration and Wildcard persistence; scenario comparison uses common as-of cutoff and explicit assumptions. See `docs/features/squad_builder.md` for detailed UX and data contract.

### 4.7 Squad optimization

Treat this as a separate layer that consumes fixture/gameweek forecasts. Start with simple lineup/captain selection for a fixed 15-player squad, then wildcard and transfers.

Validate current rules and encode squad size, positional counts, club limit, selection formations, starter/bench requirements, captain and vice-captain, budget, buy/sell prices, free transfers, transfer penalties, chips and event-specific rules. Represent blank/double gameweeks correctly. Public picks reflect the last deadline; current pending changes, actual sale values and budget/free-transfer/chip information may need manual confirmation.

Use integer/binary decisions with clearly defined objective. First maximize expected points under transparent short-term constraints; later multi-GW planning with transfer state, discounted horizon and hit penalties. Where useful model availability, bench/autosub or captain/vice-captain fallback explicitly; don't claim simple deterministic lineup optimization models these. Add uncertainty/risk preferences only after the risk-neutral baseline. Test feasibility and sensible toy cases. Always show assumptions and distinguish suggestions from automatic actions.

## 5. Proposed technical architecture

Initial stack recommendation (to be agreed with owner): Python 3.12 or another explicitly supported, pinned version; pandas/NumPy, requests or httpx, SciPy, statsmodels, DuckDB/Parquet, Streamlit/Plotly, pytest, Ruff; optional scipy.optimize.milp or OR-Tools later. Python is suggested for an integrated analytics and application stack; R/Shiny is a viable alternative if preferred before implementing.

Single modular application, not microservices. Model, feature and data code must work without the GUI so we can test it in CI and reuse it in future interfaces.

Suggested initial layout (create only the directories/files needed for the current phase):

```
fpl-analytics-lab/
  AGENTS.md
  PROJECT_BRIEF.md
  .agents/skills/                # shared Codex / Antigravity workflows
  README.md
  pyproject.toml                  # dependencies, tool settings, package metadata
  requirements.txt                # deployment dependencies, synchronized/derived if needed
  .gitignore
  .env.example                    # only if needed; no secrets
  app.py                          # Streamlit entry point
  src/fpl_lab/
    ingestion/
    features/
    models/
    scoring/
    evaluation/
    squad/                      # manual builder, validation, chips and forecasts
    optimization/
    ui/
  tests/
    fixtures/                     # synthetic or permitted small fixtures
  scripts/                       # data refresh, train/predict/evaluate, as needed
  data/                          # ignored data outputs; document layout
  docs/
    PROJECT_STATE.md
    data_sources.md
    models/
    features/                    # Squad Builder and other feature specs
    decisions/
  .github/workflows/ci.yml
```

Define consistent commands for setup, data refresh, test, lint, training and local running. Prefer a versioned dependency definition and lock or pinned reproducible requirements. Verify supported Streamlit deployment dependency formats before choosing a package manager; keep a single source of dependency truth or a documented export process. Keep Windows local execution and Linux CI portable: pathlib, environment-specific commands documented, no absolute per-user paths.

Suggested core local commands (example if using conventional pip setup):

- `py -3.12 -m venv .venv` / platform equivalent
- `.venv\Scripts\python.exe -m pip install -e ".[dev]"`
- `.venv\Scripts\python.exe -m pytest`
- `.venv\Scripts\python.exe -m ruff check .`
- `.venv\Scripts\python.exe -m streamlit run app.py`

These commands depend on the final package configuration. Do not claim they work before implementing and testing them. Prefer explicit virtual-environment interpreter on Windows, avoiding execution-policy problems. Do not globally install packages unnecessarily.

Data ingestion should be separate from interactive queries. Cache with expiration, optionally use local columnar storage. Streamlit should call a simple orchestration/service layer, not perform undocumented modeling at every rerun. Fit offline or on explicit refresh. Avoid persistent writes on ephemeral deployment systems; plan for reproducible data retrieval/rebuild and a clear last-known-good state.

## 6. Version control and CI/CD

The owner should extract the prepared starter folder (e.g. %USERPROFILE%\Desktop\FPL-Analytics-Lab), containing AGENTS.md, PROJECT_BRIEF.md, .agents/skills/ and a minimal testable skeleton, and open that exact root in either assistant. Use Git as the shared context between assistants. GitHub remote can start private; do not publish personal config/data. The owner approves first remote creation, first push and deployment.

Initial development:

1. Inspect prerequisites: local Python, Git, editor/agent environment. Install only what is needed and explain why.
2. Initialize Git if no repository already exists; choose main as stable branch. Set .gitignore before any commit; exclude .venv, secrets, caches, personal configs, raw large data and generated outputs as appropriate.
3. Create a minimal project skeleton, README, testable package, minimal app, project state and first smoke test. Do not build every future module yet.
4. Establish CI on GitHub Actions (push and pull_request triggers) using a fixed Python version, dependency setup, lint, offline unit tests and app import/smoke checks. Avoid requiring live FPL access for ordinary CI. Report actual CI results. A separate scheduled/live data refresh is optional later, after source terms and deployment behavior are clear.
5. Develop as small feature branches or agreed lightweight workflow. For each phase: plan, implement, test, update state/docs, commit. Review changes, then push/merge when approved.
6. When stable, deploy an explicitly approved known-good branch/app version and verify production startup, data refresh and error handling. Document how to rollback to a known-good version. Avoid paid runners/services or enabling charges without approval.

CI = continuous integration: automated checks of changes; CD = continuous delivery/deployment: make tested versions deployable or automatically release according to agreed policy. A green local test or a commit is not itself deployment.

Git commands should be explained at a high level: local repository vs remote, staging, commit, branch, merge/pull request, push and pull. Avoid blind destructive commands.

### Deployment candidates

- **Primary: Streamlit Community Cloud** (free at reference date, GitHub-connected, supports Python/Streamlit; verify current limits, app sleep, resource constraints, visibility, dependency support and persistence before release). Design for hosted app restart and limited CPU/memory, not a persistent local database requirement.
- **Alternative static analytical dashboard:** GitHub Pages with precomputed prediction artifacts refreshed by CI, if server-side interaction can be sacrificed. This is not equivalent to a running Streamlit backend.
- If needs grow: reassess available free hosting and cloud persistence options at that time; do not assume any provider's free tier or availability. Owner wants an initially free solution.

Do not enable public deployment until source/data licensing, user data handling, setup instructions, successful tests and the owner have been checked.

## 7. Roadmap, deliverables and gates

| Phase | Deliverable | Acceptance gate |
|---|---|---|
| 0 — Foundation | Local Windows-compatible setup, Git repo, environment, package/app skeleton, README, state, tests, CI proposal/workflow | Local app starts, local tests/lint pass or clearly documented blocker, clean Git status after approved commit; no external publishing without consent |
| 1 — Data | Robust FPL API client, historical ingest, validated tables, data dictionary, freshness/metadata, cached read path | Verified real API sample/schema; unavailable fields explicit; fixtures/player keys and season handling tested; offline unit tests |
| 2 — EDA | Interactive player/fixture explorer and descriptive diagnostics | Meaningful rolling/per-90 metrics, sample thresholds, no misleading missing values, validated UI tables |
| 3 — Fixture model | Two-Poisson model, baselines, probability outputs, rolling backtest and model card | Identifiability, normalized PMF incl. tail handling, known toy cases, pre-cutoff training, calibration and benchmark report |
| 4 — xPts v1 | Interpretable player projection for per-fixture and per-GW scoring, breakdown, multiple-GW horizon | Tested scoring including 0/59/60 min, saves/concession/DEFCON thresholds, blank/DGW and comparably timed backtest; status/minutes assumptions exposed |
| 4b — Squad Builder | Manual editable squads, current prices/budget, custom start GW and horizon, XI + captain forecasts, named comparison scenarios | Valid budget/position/club constraints; missing vs zero, blank/DGW, Free Hit restore vs Wildcard persist, snapshot and baseline comparisons tested |
| 5 — Refinement | Better component distributions, shrinkage, calibration and uncertainty if justified | Model comparison shows documented out-of-sample performance or candidly rejects the change |
| 6 — My Team | Public team import and useful team analysis/lineup | Owner confirms live squad/budget gaps; no automatic FPL modifications |
| 7 — Optimization | Lineup/captain optimizer, then wildcard/transfer planning | Verified season-specific constraints, feasible results, tested toy cases and transparent objectives |
| 8 — Delivery | Polished UI, robust errors, approved deployment and usage documentation | CI passes, hosted smoke test, source/privacy/attribution reviewed, deploy and rollback instructions |

Phases may be revised with owner input. Small useful increments are preferable to an overengineered first release.

## 8. Handoff and next task for an AI agent

When first given the two project documents:

- Summarize the intended product and confirm assumptions about Python/Streamlit, data storage, GitHub privacy and first scope.
- Inspect the LOCAL folder/environment and existing files; do not assume you can access the owner's thesis or previous ChatGPT conversations.
- Propose a short Phase 0 plan and explain Git, virtual environment, dependency file, tests and CI/CD in accessible terms.
- Implement only Phase 0 after agreement on significant choices. Verify setup and tests. Do not immediately implement the complete application, train every model, create a public repository or deploy anything.
- Write a useful project state file with exact commands run, outcomes, outstanding decisions and the next step for either Codex or Antigravity.
- Tell owner what to do/verify manually in Windows/GitHub, if needed. Do not claim remote/local actions or checks that were not performed.

On later sessions the agent should read AGENTS.md, this brief, current state, Git status and relevant documentation/code; use the relevant portable project skill from .agents/skills/; continue the agreed phase. Both tools share the same Git working tree. Never have two agents edit the same branch/working tree simultaneously unless collaboration is explicitly coordinated.

## 9. References verified during initial planning

- FPL official scoring explanation (2026/27): https://www.premierleague.com/en/news/2174909/fpl-basics-scoring
- FPL help: https://fantasy.premierleague.com/en/help
- FPL API base: https://fantasy.premierleague.com/api/ (public endpoints subject to access and schema verification)
- Community data and historical xP leakage warning: https://github.com/vaastav/Fantasy-Premier-League
- Example current-season file: https://github.com/vaastav/Fantasy-Premier-League/blob/master/data/2026-27/gws/gw1.csv
- Codex repository instructions: https://learn.chatgpt.com/docs/agent-configuration/agents-md
- Google Antigravity customization discovery: https://antigravity.google/docs/customization-discovery/
- Codex skill discovery: https://learn.chatgpt.com/docs/build-skills
- Antigravity skills: https://antigravity.google/docs/skills/
- FPL chip FAQ and Free Hit restoration: https://fantasy.premierleague.com/help/faqs
- Streamlit Community Cloud: https://docs.streamlit.io/deploy/streamlit-community-cloud
- GitHub Actions billing/usage: https://docs.github.com/en/actions/concepts/billing-and-usage

Do not treat the current contents of these external services or dependency plans as immutable; verify at implementation time.
