---
name: platform-packaging
description: "Build Windows/macOS packages, native integrations, signing and installers."
---

# Platform Packaging

Read root AGENTS.md and relevant docs: ARCHITECTURE.md, ROADMAP.md.

## Workflow

1. Verify OS/architecture/toolchain, dependencies, entitlements, signing availability.
2. Write a scoped gap report and acceptance criteria before changing code. Preserve existing user changes.
3. Create reproducible platform-specific build, native menus/print/file associations, installer and uninstall.
4. Run targeted and full relevant checks; record command, environment and result.
5. Run actual install/upgrade/rollback smoke tests on target OS; never fabricate notarization or signatures.
6. Update feature status, changelog and documentation only where supported by evidence. Report blockers and next action.

## Deliverables

Scoped diff or review, acceptance evidence, limitations, relevant docs updates. Do not treat skill guidance as permission to publish, transfer documents or bypass security.
