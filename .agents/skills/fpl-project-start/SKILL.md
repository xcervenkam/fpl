---
name: fpl-project-start
description: Onboard the local FPL Analytics Lab project. Use for first setup, Python environment, dependency choices, initial Git repository and Phase 0.
---

# fpl-project-start

## Workflow
1. Read root AGENTS.md, PROJECT_BRIEF.md, README.md and docs/PROJECT_STATE.md. Inspect real working directory, installed Python/Git, existing environment and Git status.
2. Confirm stack/versions with owner; explain why a virtual environment and dependency definitions are needed. Do not assume Windows has py, git or any dependency installed.
3. Review the starter, install only agreed project dependencies in an isolated environment, verify package installation and choose documented lock/export strategy. Do not modify global settings unnecessarily.
4. Run pytest, Ruff and app smoke/startup. If dependencies are inaccessible, report what could and could not run; never fabricate success.
5. Before initializing Git, review .gitignore for data, secrets, personal config and environment outputs. Do not initialize over an existing repository. Explain commit/branch/remote. Ask before first remote, push or publication.
6. Verify CI workflow matches local commands. Proceed to Phase 1 only once acceptance gates are agreed/met. Update docs/PROJECT_STATE.md.

## Output
Short setup plan, concrete commands actually checked, plain Czech explanation, remaining decisions, and next step. Do not implement all future models during onboarding.
