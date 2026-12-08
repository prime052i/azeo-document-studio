---
name: incident-debugging
description: "Diagnose crashes, regressions, CI failures, data loss and production incidents."
---

# Incident Debugging

Read root AGENTS.md and relevant docs: REPOSITORY_MAINTENANCE.md, QUALITY_SECURITY.md.

## Workflow

1. Preserve evidence, reproduce on minimal non-sensitive fixture, identify affected versions.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Isolate root cause, implement narrow fix and regression, verify rollback/recovery.
4. Run targeted and full relevant checks; record command, environment and result.
5. Report facts versus hypotheses, avoid deleting logs or user data, escalate unresolved security risk.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
