# FPL Analytics Lab

An original, statistically grounded decision-support application for Fantasy Premier League. This is an **early development project, not a finished application**. A read-only local data pipeline and an initial player and fixture overview are available; prediction models are not implemented yet.

## Getting started on Windows

Open the project root in Codex or Antigravity. The project uses Python 3.14 and an isolated `.venv` environment. In this local setup Python 3.14.11 is installed in the ignored `.python` directory. Neither directory is stored in Git.

From the project root in PowerShell, using that local Python installation:

```powershell
.\.python\python.exe -m venv .venv
.\.venv\Scripts\python.exe -m pip install uv==0.14.0
.\.venv\Scripts\uv.exe sync --locked --extra dev --inexact --python .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On another computer, use your own Python 3.14 installation, for example `py -3.14 -m venv .venv` for the first command. `pyproject.toml` defines direct dependencies; `uv.lock` records resolved versions and hashes, including for Linux CI. After changing dependencies, run `uv lock`, verify installation and tests, and commit both files together. `requirements.txt` is a deployment placeholder; verify its use and relationship to the lock before deploying. The application does not currently connect to an FPL account.

## Fetch a local FPL snapshot

From the project root, choose the actual current season explicitly:

```powershell
.\.venv\Scripts\python.exe -m fpl_lab.ingestion.snapshot --season 2026-27
```

Raw JSON and validated Parquet tables are written under ignored `data/raw/` and `data/processed/`. The command reuses a completed snapshot for up to 60 minutes; add `--max-age-minutes 0` to request a fresh one. Season labels are supplied by the user and are not independently verified against the API. See `docs/data_sources.md` for timestamps, validation, limitations and source terms. This command requires network access; ordinary tests do not.

## Explore the snapshot

Run the Streamlit command above after fetching a snapshot. Choose Czech or English in the sidebar, then explore players, fixtures and data quality in the tabs. Player filters cover name, club and position; fixture filters cover gameweek and club. The application validates the newest local snapshot against its raw source files and shows an explanation if it is missing or invalid. It displays the source timestamps and warns when the older source is more than 24 hours old. Refresh the snapshot manually; opening the app does not fetch live data. The season label is supplied during import, and season xG/xA are observed cumulative values, not forecasts. Unknown availability is not treated as zero. See `docs/data_quality.md` for the latest recorded audit and its limitations.

## Import player histories

Start a complete, sequential import using a completed baseline snapshot directory:

```powershell
.\.venv\Scripts\python.exe -m fpl_lab.ingestion.player_history --snapshot data\processed\SNAPSHOT_ID --interval 1
```

Use the actual snapshot directory in place of `SNAPSHOT_ID`. This can take more than ten minutes for hundreds of players. The command prints a checkpoint path; if interrupted, resume that same run with `--resume data\raw\player-history\RUN_ID --interval 1`. Run only one process for a given checkpoint. A 429 response stops the run; resume later rather than repeatedly retrying. The completed output is a normalized player-fixture table, while the full original response for each player remains in the raw directory. See `docs/data_sources.md` for the precise contract.

To compare gameweek endpoint coverage after an import, run `.\.venv\Scripts\python.exe -m fpl_lab.ingestion.event_coverage --history data\processed\player-history\RUN_ID`. This makes one additional public API request per event represented in the histories and writes a local comparison report. It is an opt-in live check, not part of offline tests.

## Planned features

- Player Analytics — statistics, prices, xG/xA, DEFCON, xPts and player comparisons.
- Fixture Analytics — Poisson score models, team strengths and clean-sheet probabilities.
- Squad Builder — hypothetical squads, current prices, budget, start GW and adjustable horizon, scenario comparisons, Free Hit and Wildcard.
- My Team — optional read-only import of a real FPL team.
- Squad Optimizer — lineup and transfer suggestions subject to FPL rules.
- Model Lab — reproducible model validation and diagnostics.

The initial overview supports Czech and English; future features should preserve both languages.

## Manual point-in-time capture

Before a deadline, manually run the snapshot command with `--max-age-minutes 0`, then run the player-history import using that snapshot. Once both commands finish, use the same snapshot and the completed history directory to seal an independently verified capture:

```powershell
.\.venv\Scripts\python.exe -m fpl_lab.evaluation.manual_capture seal --snapshot data\processed\SNAPSHOT_ID --history data\processed\player-history\RUN_ID --event EVENT_NUMBER
```

Replace the placeholders with the actual paths and upcoming event number. Sealing verifies raw/normalized data, roster completeness and timestamps, copies the version into ignored local storage, and records when the complete version was available. It does not create a forecast or schedule collection. Start well in advance: a full history import takes at least one request per player and may take substantially longer if interrupted.

After the event is finished and checked, manually fetch a new snapshot and record the checked deadline without re-fetching player histories:

```powershell
.\.venv\Scripts\python.exe -m fpl_lab.evaluation.manual_capture seal-deadline --snapshot data\processed\CHECKED_SNAPSHOT_ID --event EVENT_NUMBER
```

Use the printed evidence directory with the earlier capture to check input timing for an actual forecast timestamp:

```powershell
.\.venv\Scripts\python.exe -m fpl_lab.evaluation.manual_capture check --capture data\processed\captures\CAPTURE_ID --forecast-at 2026-12-29T17:00:00Z --deadline-evidence data\processed\deadline-evidence\EVIDENCE_ID
```

Replace the example timestamp with the actual forecast time. Without checked post-deadline evidence the strict retrospective check returns `awaiting_checked_deadline_evidence` and exit code 2. Add `--require-player-field FIELD` or `--require-history-field FIELD` for each additional input used by a future model. The check is not proof that a forecast existed, does not determine acceptable data freshness, and does not replace model-specific validation.

To inspect how many labels were eligible as of a chosen time, use an actual capture directory and cutoff:

```powershell
.\.venv\Scripts\python.exe -m fpl_lab.evaluation.manual_capture labels --captures data\processed\captures\CAPTURE_ID --season 2026-27 --as-of 2026-12-29T17:00:00Z
```

The Python API `latest_labels(captures, season, as_of)` selects a complete, non-overlapping label version available by the specified time and returns only eligible player-fixture rows. It never fills missing rows from older versions. `strict_inputs` provides filtered retrospective inputs with checked deadline evidence; `provisional_inputs` provides filtered pre-deadline inputs explicitly marked as awaiting that later confirmation. Future models must declare their own required fields and validate their transformations. Raw history and local capture files remain outside Git. See [the finalization and as-of decision](docs/decisions/0001-finalization-and-as-of.md) for the implemented safeguards and limitations; no forecasting or backtesting engine or automated scheduler exists yet.

## Navigation

- `AGENTS.md`: shared instructions for both assistants.
- `PROJECT_BRIEF.md`: product brief, data, models and acceptance criteria.
- `docs/PROJECT_STATE.md`: current state, checks and next actions.
- `docs/SKILLS.md`: project workflow index.
- `docs/features/squad_builder.md`: manual squad planner specification.
- `docs/data_sources.md`, `docs/data_quality.md`, `docs/models/`, `docs/decisions/`: data, quality, model and technical documentation.
- `docs/decisions/0001-finalization-and-as-of.md`: agreed backtest data and finalization safeguards.
- `src/fpl_lab/`, `tests/`: application code and tests.
- `.github/workflows/ci.yml`: GitHub Actions checks; consult the project state for actual results.

## Git and assistant handoff

Use the **same local project directory** in Codex and Antigravity. Check Git status and update the project state before changing assistants, and do not overwrite another contributor's uncommitted changes. A local commit records changes; a push publishes those commits to the configured remote.

Public FPL data will be used read-only. The application will not make transfers or activate chips in a real FPL account.
