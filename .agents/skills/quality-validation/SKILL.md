---
name: quality-validation
description: "Build and execute unit, integration, regression, golden, accuracy and security tests."
---

# Quality Validation

Read root AGENTS.md and relevant docs: QUALITY_SECURITY.md.

## Workflow

1. Define reproducible test fixture and expected behavior; inspect existing coverage.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Run targeted tests then full suite, reopen outputs independently, measure relevant metrics with versions and environment.
4. Run targeted and full relevant checks; record command, environment and result.
5. Report exact results and missing tests, never weaken assertions or claim unexecuted tests.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
