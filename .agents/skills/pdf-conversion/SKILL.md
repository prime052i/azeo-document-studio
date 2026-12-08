---
name: pdf-conversion
description: "Implement PDF conversion, source mapping, layout reconstruction and portable Markdown export."
---

# Pdf Conversion

Read root AGENTS.md and relevant docs: CONVERSION.md, QUALITY_SECURITY.md.

## Workflow

1. Inspect source geometry, page classification, content types and current engine coverage.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Extract native content, route OCR selectively, preserve unknown regions and provenance, serialize assets and manifest.
4. Run targeted and full relevant checks; record command, environment and result.
5. Reopen output, validate all pages/assets, quantify against independent gold labels; flag gaps and duplicated content.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
