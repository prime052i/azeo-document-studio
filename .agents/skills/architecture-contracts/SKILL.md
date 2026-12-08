---
name: architecture-contracts
description: "Design document model, adapters, schemas, IPC, storage and migrations; use before architectural changes."
---

# Architecture Contracts

Read root AGENTS.md and relevant docs: ARCHITECTURE.md.

## Workflow

1. Map current interfaces, data ownership, geometry and dependencies.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Write ADR with alternatives, versioned contracts, migration/rollback, compatibility tests; implement smallest slice.
4. Run targeted and full relevant checks; record command, environment and result.
5. Validate source coordinates and schema migration, preserve existing APIs, do not create empty architecture scaffolding.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
