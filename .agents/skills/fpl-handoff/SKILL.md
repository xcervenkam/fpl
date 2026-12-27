---
name: fpl-handoff
description: Resume or hand off the project between Codex and Antigravity; update project state, inspect Git and preserve work in progress.
---

# fpl-handoff

## Workflow
1. Read AGENTS.md, PROJECT_BRIEF.md, README.md, docs/PROJECT_STATE.md and relevant skill/specs. Check whether a Git repository exists, then status/current branch/recent commits/diff if so.
2. Compare documented state with actual code and test outcomes. Identify uncommitted changes, current phase, blockers, approved decisions and next bounded task. Never overwrite or silently undo existing work.
3. Select the corresponding project skill from docs/SKILLS.md; load only what is needed. Ask only for meaningful missing choices or approvals.
4. For handoff, update docs/PROJECT_STATE.md with completed work, exact commands and true outcomes, current branch/commit if applicable, remaining risks, next task and pending decisions. Reference code/model/ADR locations, not inaccessible chat history.
5. If switching tools, finish current edit or document outstanding uncommitted work. Don't run both assistants concurrently on the same working tree without coordination.

## Output
Brief Czech status: what exists, what was tested, what remains, how to continue; no invented external actions.
