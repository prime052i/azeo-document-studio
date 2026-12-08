---
name: markdown-editor
description: "Develop Markdown source/WYSIWYG, preview, math, tables, assets and AST roundtrip."
---

# Markdown Editor

Read root AGENTS.md and relevant docs: UI_UX.md, CONVERSION.md.

## Workflow

1. Inspect dialect, source ranges, current renderer and unsupported syntax.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Maintain loss-aware AST, undo/redo, relative asset resolver, sanitized HTML and offline behavior.
4. Run targeted and full relevant checks; record command, environment and result.
5. Test roundtrip and source sync; reject executable content and remote asset loading.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
