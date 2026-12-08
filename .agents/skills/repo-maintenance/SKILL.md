---
name: repo-maintenance
description: "Maintain Git repository, CI, branches, pull requests and hygiene; use for repository changes or CI failures."
---

# Repo Maintenance

Read root AGENTS.md and relevant docs: REPOSITORY_MAINTENANCE.md.

## Workflow

1. Inspect git status, branch, diff and CI failure logs; preserve user changes.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Stage only explicitly authorized files, group semantic changes, fix root cause, run tests, prepare PR evidence.
4. Run targeted and full relevant checks; record command, environment and result.
5. Never reset, force push, delete branches, publish or rewrite history without explicit authorization.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
