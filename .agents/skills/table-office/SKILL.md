---
name: table-office
description: "Implement table extraction and Word, Excel, PowerPoint or Office import/export."
---

# Table Office

Read root AGENTS.md and relevant docs: CONVERSION.md, FEATURE_MATRIX.md.

## Workflow

1. Identify visual versus editable contract; inspect tables, geometry, styles and format-specific limitations.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Preserve raw strings, spans, source cells, signs/units; prevent formula injection; construct target native objects where supported.
4. Run targeted and full relevant checks; record command, environment and result.
5. Reopen OOXML, compare values/geometry/editable objects; never claim original formulas or animations recovered.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
