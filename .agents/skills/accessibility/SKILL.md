---
name: accessibility
description: "Review and implement accessibility, keyboard navigation, PDF tagging and platform assistive technology."
---

# Accessibility

Read root AGENTS.md and relevant docs: UI_UX.md, FEATURE_MATRIX.md.

## Workflow

1. Inspect screen/task, focus order, labels, contrast, target size, UIA/VoiceOver and document tags.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Add accessible semantic controls, keyboard alternatives, live status, scalable layout and tagged PDF where supported.
4. Run targeted and full relevant checks; record command, environment and result.
5. Test actual screen reader and keyboard-only tasks; do not claim compliance without evidence.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
