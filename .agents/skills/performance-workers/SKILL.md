---
name: performance-workers
description: "Optimize render/cache/job scheduling and isolate worker processes for large documents."
---

# Performance Workers

Read root AGENTS.md and relevant docs: ARCHITECTURE.md, QUALITY_SECURITY.md.

## Workflow

1. Profile representative inputs, record wall time, RSS, disk and hardware; identify bottleneck.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Bound queues, caches, parallelism, pixels and subprocess resources; support cancel, timeout and checkpoints.
4. Run targeted and full relevant checks; record command, environment and result.
5. Compare before/after p50/p95 and high-water memory; test crash/recovery and correctness regression.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
