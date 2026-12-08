---
name: dependency-licensing
description: "Evaluate libraries, SDKs, model weights, licenses, lockfiles and dependency upgrades."
---

# Dependency Licensing

Read root AGENTS.md and relevant docs: REFERENCES.md, QUALITY_SECURITY.md.

## Workflow

1. Inspect direct/transitive packages, upstream license/model terms, platform wheels and advisories.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Record versions, checksums, license obligations, alternatives, lock strategy and compatibility tests.
4. Run targeted and full relevant checks; record command, environment and result.
5. Block redistribution where terms unresolved; do not assume code license applies to model weights.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
