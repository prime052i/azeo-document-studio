---
name: document-security
description: "Threat-model document parsing, sandbox, redaction, signing, privacy and permissions."
---

# Document Security

Read root AGENTS.md and relevant docs: QUALITY_SECURITY.md, SECURITY.md.

## Workflow

1. Identify trust boundaries, attacker-controlled inputs, privileges and sensitive data.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Apply least privilege, worker isolation, limits, no network, safe paths, strict sanitizer and atomic operations.
4. Run targeted and full relevant checks; record command, environment and result.
5. Fuzz and independently verify permanent redaction/signature semantics; block release on unresolved critical risks.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
