# PROJECT_STATE

**Phase:** 1 — first current-data ingestion increment implemented locally; historical import deferred.

## Current-data increment — 2026-12-27

- Owner approved raw JSON snapshots plus normalized Parquet, and prioritizing the current FPL API over the historical import. The first implementation covers public `bootstrap-static/` and `fixtures/` only, with bounded retries, a 60-minute cache, explicit season argument, UTC source timestamps, content hashes and a manifest. `pandas` and `pyarrow` are direct locked dependencies. Data and app/model code remain separate.
- Final live smoke produced `data/processed/20261227T202941Z-695cfe42` (schema version 2), with 689 players, 20 teams, 38 events, four positions and 380 fixtures; a second invocation reused it from cache. Earlier local smoke snapshots remain in the ignored data directories. Data are not committed. Season is user-supplied, not verified by the API.
- Source inspection also checked one player history and current-event live endpoint, but they are not yet ingested. Historical 2026-27 merged data reached GW10 while the live current event was GW17. Its updater cadence, xP leakage risk and unverified data rights are documented in `docs/data_sources.md`; historical import remains deferred.
- Local checks after implementation: `.venv\Scripts\python.exe -m pytest` — **16 passed**; `.venv\Scripts\python.exe -m ruff check .` — **passed**; `uv lock --check --offline` with a writable local cache — **passed**; `python -m pip check` — **no broken requirements**. Live refresh and a separate cache reuse succeeded. Linux/GitHub CI has not yet been run on this increment. No forecasts, models or app data display exist. Existing snapshots are not automatically used as fallback on failed refresh.

## Foundation — 2026-12-27

- Owner approved Python 3.14.11, Streamlit, pytest and Ruff. Python 3.12 and 3.13 were reconsidered because their latest security-only releases do not provide official Windows binary installers. Official Python 3.14.11 Windows x64 installer was downloaded from python.org and its SHA-256 matched the official release page. It was installed in ignored `.python/`, without adding it to PATH; `.venv/` was created from it.
- `pyproject.toml` specifies Python 3.14 and direct dependencies. `uv==0.14.0` resolved 41 packages into `uv.lock`, including hashes and platform-specific resolution. Local installation: `.venv\Scripts\uv.exe sync --locked --extra dev --inexact --python .venv\Scripts\python.exe`. The `--inexact` option retains uv itself in the environment. `requirements.txt` remains a deployment placeholder, not a verified locked deployment export.
- Local checks: `.venv\Scripts\python.exe -m pytest` — **5 passed** including Streamlit AppTest; `.venv\Scripts\python.exe -m ruff check .` — **passed**; `.venv\Scripts\python.exe -m pip check` — **no broken requirements**. `uv lock --check --offline` passed using a writable cache under `.venv`. Streamlit was started headlessly on localhost and `/_stcore/health` returned HTTP 200 `ok`; the temporary server was stopped.
- `.github/workflows/ci.yml` uses Python 3.14, uv 0.14.0, locked dev dependencies, Ruff and offline tests on Linux. GitHub run 52165225642 for commit `9b5dba2` failed at checkout: the runner could not fetch the SHA-256 commit, and later checks were skipped. The checkout step now sets `GIT_DEFAULT_HASH=sha256` so its newly initialized Git repository matches the remote object format. [Run 52165722935](https://github.com/xcervenkam/fpl/actions/runs/52165722935) for commit `154b1d7` passed checkout, Python setup, locked installation, lint and offline tests.
- Remote `origin` is `https://github.com/xcervenkam/fpl.git`. Its existing `main` contains initial commit `fc576e39aa781cd89a069a085727213af4925b1a8b2c0d1d72d42c7900ff6027` with README and MIT LICENSE. It uses SHA-256 Git objects; the initially empty local SHA-1 repository could not fetch it. The local project now uses the cloned SHA-256 metadata, starts from that commit, preserves LICENSE, and keeps the previous empty Git metadata as an ignored backup under `.remote-inspection/`. No remote history was changed.
- `.gitignore` protects `.venv`, `.python`, the inspection/backup directory, `.env`, documented personal config and data/output directories. Arbitrary files elsewhere under `data/` and `config/` are not automatically private; inspect staged files before each commit.
- At the end of Phase 0 there were no live FPL data or models. The owner approved and the first project commit was pushed to `origin/main`.

## Next actions

1. Verify and document the completed first data increment, then review the next scope with the owner. Never force-push.
2. Later increments need player-fixture histories, strict as-of modeling, fixture finalization and rescheduling, historical import/source rights, and data display/freshness. Do not assume present cumulative values existed at prior deadlines.

## Handoff

Owner preference: communicate in Czech; write repository documentation, including README, in English. The future UI must offer a Czech/English language switch; it is not implemented yet.

Use the same root directory for Codex and Antigravity. Check `git status --short --branch`, recent history and this file before changes. See README for setup and commands, `docs/SKILLS.md` for workflows, and `PROJECT_BRIEF.md` for the roadmap. Never commit credentials, a real manager ID, private scenario data or raw unlicensed datasets.
