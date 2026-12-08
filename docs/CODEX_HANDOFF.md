# Codex handoff

Open repository root in Codex. Read `AGENTS.md`, README, master design, architecture, roadmap, feature matrix and quality/security. Skills discovered from `.agents/skills/<name>/SKILL.md` (uppercase singular). Invoke `$project-maintenance`, `$repo-maintenance`, `$pdf-conversion`, etc. Skills complement AGENTS, not enforce tool permissions. Keep changes small, evidence-based and compatible with existing functionality. Never run destructive git actions or upload confidential documents.

Original 0.2 implementation brief, retained for reference. Current status and the next milestone are in [the roadmap](ROADMAP.md).

> Read AGENTS.md and docs/ROADMAP.md. Use $project-maintenance, $architecture-contracts, $pdf-conversion, $quality-validation and $repo-maintenance. Inspect current repo and run existing tests. Implement milestone 0.2 incrementally: versioned canonical document model, typed page geometry, native extraction with block provenance and source mapping, adapters preserving baseline API. Add rotated/cropped PDF and source coverage regression fixtures. Do not claim OCR/layout or platform support without verification. Run targeted and full tests, report evidence, update FEATURE_MATRIX, CHANGELOG and ROADMAP status. Do not commit/push or install heavyweight models without permission. Report blockers and next action.

Suggested later prompts: native desktop milestone uses `$desktop-ui`, `$platform-packaging`; OCR `$ocr-layout`, tables `$table-office`, math `$equations-graphics`; print `$print-publishing`; security `$document-security`; release `$release-qualification`. For each milestone write discovery, gap, plan, implementation, verification, exercise, audit, report and release gate. If blocked, deliver safe partial work with explicit missing prerequisites.

## Historical 0.1 evidence

Linux container, Python 3.13.5; `python -m pytest -q`: 11 passed. Test fixtures generated locally with ReportLab, reopen PDF/DOCX/XLSX/PPTX and verify basic contents. No browser E2E, native Windows/macOS build, dependency audit, OCR benchmark, security fuzzing, printer test or installer. No Cargo in environment. See README and QUALITY_SECURITY. Existing package metadata uses version ranges, not a lockfile. Next qualify supported dependency versions and generate platform locks.

The [0.2 verification record](evidence/milestone-0.2.md) covers the native model, compatibility fixture and macOS browser export.

The [0.3 desktop record](evidence/milestone-0.3.md) covers the macOS ARM64 development app. The Windows execution gate remains pending.
