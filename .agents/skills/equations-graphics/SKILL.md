---
name: equations-graphics
description: "Implement formula recognition, LaTeX, figures, vector graphics and diagram preservation."
---

# Equations Graphics

Read root AGENTS.md and relevant docs: CONVERSION.md.

## Workflow

1. Identify equation/figure regions, native embedded images, vector paths and overlays.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Preserve rendered crop and caption; verify safe SVG or use PNG; generate candidate LaTeX with provenance.
4. Run targeted and full relevant checks; record command, environment and result.
5. Validate rendering, symbol structure and original-region completeness; never replace uncertain content with hallucinated text.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
