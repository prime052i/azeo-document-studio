---
name: ocr-layout
description: "Implement OCR, page classification, reading order and layout engines."
---

# Ocr Layout

Read root AGENTS.md and relevant docs: CONVERSION.md, QUALITY_SECURITY.md.

## Workflow

1. Determine native/scanned/hybrid and language coverage; check model license and hardware.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Use bounded regional recognition, geometry transforms, preserve native text, deduplicate overlapping OCR.
4. Run targeted and full relevant checks; record command, environment and result.
5. Measure CER/WER and reading-order metrics against labeled data; preserve crops for low-confidence results.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
