---
name: print-publishing
description: "Implement print previews, PDF generation, templates, native printing and virtual printer research."
---

# Print Publishing

Read root AGENTS.md and relevant docs: MASTER_DESIGN.md, UI_UX.md.

## Workflow

1. Identify renderer, page sizes, printer capabilities and OS constraints.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Use deterministic layout, pagination, embedded licensed fonts, imposition and preview matching; isolate driver work.
4. Run targeted and full relevant checks; record command, environment and result.
5. Compare printed/PDF output and actual OS printer behavior; no privileged driver installation without approval.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
