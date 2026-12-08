---
name: pdf-editing
description: "Implement PDF annotations, page operations, object editing and non-destructive saves."
---

# Pdf Editing

Read root AGENTS.md and relevant docs: FEATURE_MATRIX.md, ARCHITECTURE.md.

## Workflow

1. Inspect PDF restrictions, signatures, forms, content streams and supported SDK capabilities.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Apply command with undo, atomic save-as, preserve annotations/bookmarks according to explicit policy.
4. Run targeted and full relevant checks; record command, environment and result.
5. Reopen output independently, compare rendering and extraction, warn about signature invalidation; no false redaction.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
