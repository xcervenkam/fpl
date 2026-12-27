# Project skills — Codex + Antigravity

All project skills are in `.agents/skills/<name>/SKILL.md`, a shared workspace-scoped location supported by both tools. Keep these files versioned together with the code. Don't maintain duplicate copies for different assistants.

| Skill | When to use |
|---|---|
| fpl-project-start | Initial setup and environment/repo onboarding |
| fpl-data | API ingestion, historical tables, data contracts and price snapshots |
| fpl-fixture-model | Team/fixture statistical modeling and score distributions |
| fpl-xpts | Player scoring components, minute model, xPts and horizon aggregation |
| fpl-squad-builder | Manual squad editor, constraints, prices, scenario comparison/Free Hit/Wildcard |
| fpl-optimizer | Starting XI/captain/squad/transfer optimization |
| fpl-backtest | Backtesting, data leakage, model metrics and calibration |
| fpl-web-ui | Web app pages, controls, tables, errors and model transparency |
| fpl-git-ci-cd | Coding quality, Git workflow, CI and deployment |
| fpl-handoff | Switch assistants, summarize work and keep repository state up to date |

Examples:
- Codex: `$fpl-squad-builder` then task.
- Antigravity: `/fpl-squad-builder` then task.
- Both: "Použij skill fpl-squad-builder a navrhni model dat pro vlastní sestavy." If automatic discovery is unavailable, directly read its SKILL.md.
- Use only the skills relevant to the task. Skills supplement AGENTS.md rather than replacing it.

Docs:
- https://learn.chatgpt.com/docs/build-skills
- https://antigravity.google/docs/skills/
