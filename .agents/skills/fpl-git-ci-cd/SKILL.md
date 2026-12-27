---
name: fpl-git-ci-cd
description: Make or review engineering changes, test/lint workflow, Git commits/branches, GitHub Actions CI and releases/deployment.
---

# fpl-git-ci-cd

## Workflow
1. Read AGENTS.md and check current branch, dirty changes and recent history. Never overwrite another participant's edits or rewrite shared history.
2. Explain plan and meaningful IT choice in Czech. Keep changes scoped; if adjusting dependencies, synchronize versions/lock/export and check Windows/Linux portability.
3. Run relevant unit tests, Ruff and integration/app smoke locally. Normal CI must not depend on live FPL API. Report blocked checks truthfully.
4. Review git diff and gitignore before staging; exclude secrets, private IDs, raw data, local env and unlicensed files. Ask before first remote/push/merge/publication, paid service or public deployment. Use agreed workflow once approved.
5. Verify GitHub Action YAML, permissions, triggers and actual CI status after authorized push, not merely workflow presence.
6. Deploy only approved known-good release. Verify live app startup, data refresh, visibility, fees/limits and rollback. Avoid relying on ephemeral disk as durable storage.
7. Update docs/PROJECT_STATE.md and ADRs for significant decisions.

## Output
List actual commands and results, scoped Git changes, CI status, rollback/next step; do not claim that a draft workflow is a successful deployment.
