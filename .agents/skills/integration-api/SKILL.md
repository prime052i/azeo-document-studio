---
name: integration-api
description: "Develop typed API, MCP, automation, plugin and enterprise integrations."
---

# Integration Api

Read root AGENTS.md and relevant docs: ARCHITECTURE.md, QUALITY_SECURITY.md.

## Workflow

1. Identify capability boundaries, authorization, protocol versions and privacy implications.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Implement narrow typed commands, validation, idempotency, explicit consent for writes/cloud, audit without secrets.
4. Run targeted and full relevant checks; record command, environment and result.
5. Test malformed requests, authorization, cancellation and version compatibility; default local and disabled external services.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
