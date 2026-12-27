# FPL Analytics Lab

An original, statistically grounded decision-support application for Fantasy Premier League. This is an **early development project, not a finished application**. A first read-only data snapshot pipeline is available; prediction models and a data-driven UI are not implemented yet.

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

The future application should offer a Czech/English language switch. It is not implemented in the starter.

## Backtesting and data availability

The agreed design requires recorded pre-deadline inputs and conservative eligibility for FPL points; it never replaces missing historical snapshots with later data. See [the finalization and as-of decision](docs/decisions/0001-finalization-and-as-of.md) for the proposed rules, coverage limitations and tests. These rules and automated pre-deadline collection are **not implemented yet**; the current history table may contain provisional results.

## Navigation

- `AGENTS.md`: shared instructions for both assistants.
- `PROJECT_BRIEF.md`: product brief, data, models and acceptance criteria.
- `docs/PROJECT_STATE.md`: current state, checks and next actions.
- `docs/SKILLS.md`: project workflow index.
- `docs/features/squad_builder.md`: manual squad planner specification.
- `docs/data_sources.md`, `docs/models/`, `docs/decisions/`: data, model and technical documentation.
- `docs/decisions/0001-finalization-and-as-of.md`: agreed backtest data and finalization design, awaiting implementation.
- `src/fpl_lab/`, `tests/`: application code and tests.
- `.github/workflows/ci.yml`: GitHub Actions checks; consult the project state for actual results.

## Git and assistant handoff

Use the **same local project directory** in Codex and Antigravity. Check Git status and update the project state before changing assistants, and do not overwrite another contributor's uncommitted changes. A local commit records changes; a push publishes those commits to the configured remote.

Public FPL data will be used read-only. The application will not make transfers or activate chips in a real FPL account.
