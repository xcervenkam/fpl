# PROJECT_STATE

**Phase:** 0 — local foundation verified; CI checkout fix awaiting verification.

## Foundation — 2026-12-27

- Owner approved Python 3.14.11, Streamlit, pytest and Ruff. Python 3.12 and 3.13 were reconsidered because their latest security-only releases do not provide official Windows binary installers. Official Python 3.14.11 Windows x64 installer was downloaded from python.org and its SHA-256 matched the official release page. It was installed in ignored `.python/`, without adding it to PATH; `.venv/` was created from it.
- `pyproject.toml` specifies Python 3.14 and direct dependencies. `uv==0.14.0` resolved 41 packages into `uv.lock`, including hashes and platform-specific resolution. Local installation: `.venv\Scripts\uv.exe sync --locked --extra dev --inexact --python .venv\Scripts\python.exe`. The `--inexact` option retains uv itself in the environment. `requirements.txt` remains a deployment placeholder, not a verified locked deployment export.
- Local checks: `.venv\Scripts\python.exe -m pytest` — **5 passed** including Streamlit AppTest; `.venv\Scripts\python.exe -m ruff check .` — **passed**; `.venv\Scripts\python.exe -m pip check` — **no broken requirements**. `uv lock --check --offline` passed using a writable cache under `.venv`. Streamlit was started headlessly on localhost and `/_stcore/health` returned HTTP 200 `ok`; the temporary server was stopped.
- `.github/workflows/ci.yml` uses Python 3.14, uv 0.14.0, locked dev dependencies, Ruff and offline tests on Linux. GitHub run 52165225642 for commit `9b5dba2` failed at checkout: the runner could not fetch the SHA-256 commit, and later checks were skipped. The checkout step now sets `GIT_DEFAULT_HASH=sha256` so its newly initialized Git repository matches the remote object format; a new CI run must verify the fix and remaining Linux checks.
- Remote `origin` is `https://github.com/xcervenkam/fpl.git`. Its existing `main` contains initial commit `fc576e39aa781cd89a069a085727213af4925b1a8b2c0d1d72d42c7900ff6027` with README and MIT LICENSE. It uses SHA-256 Git objects; the initially empty local SHA-1 repository could not fetch it. The local project now uses the cloned SHA-256 metadata, starts from that commit, preserves LICENSE, and keeps the previous empty Git metadata as an ignored backup under `.remote-inspection/`. No remote history was changed.
- `.gitignore` protects `.venv`, `.python`, the inspection/backup directory, `.env`, documented personal config and data/output directories. Arbitrary files elsewhere under `data/` and `config/` are not automatically private; inspect staged files before each commit.
- No live FPL data, trained models, completed Squad Builder UI, optimizer, actual user scenarios or deployment exist. The owner approved and the first project commit was pushed to `origin/main`.

## Next actions

1. Commit and push the focused checkout fix, then verify the actual GitHub Actions run for that commit and address failures without claiming CI success prematurely. Never force-push.
2. Record actual CI results here, including the tested commit and run link.
3. Before Phase 1, agree the data-source/storage scope. Inspect current FPL endpoint responses and source terms, define raw snapshot metadata and validation contracts, and design offline synthetic/mocked tests. Do not start Phase 1 implementation without owner approval.

## Handoff

Owner preference: communicate in Czech; write repository documentation, including README, in English. The future UI must offer a Czech/English language switch; it is not implemented yet.

Use the same root directory for Codex and Antigravity. Check `git status --short --branch`, recent history and this file before changes. See README for setup and commands, `docs/SKILLS.md` for workflows, and `PROJECT_BRIEF.md` for the roadmap. Never commit credentials, a real manager ID, private scenario data or raw unlicensed datasets.
