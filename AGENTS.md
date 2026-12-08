# Azeo Document Studio — repository instructions

## Mission and scope
Build local-first commercial-grade Windows/macOS PDF and Markdown studio, high-fidelity PDF→Markdown/Word/Excel/PowerPoint and reverse conversions, print/publish, Acrobat-class features. Current version 0.1.0 is a limited working baseline. Read README and docs/MASTER_DESIGN.md, FEATURE_MATRIX.md, ARCHITECTURE.md, UI_UX.md, CONVERSION.md, ROADMAP.md, QUALITY_SECURITY.md, REPOSITORY_MAINTENANCE.md. Keep docs aligned to evidence.

## Mandatory workflow
1. Discover: inspect git status, current implementation/tests, relevant docs and issue. Preserve user changes.
2. Gap: compare requirements to verified behavior, identify blockers and unsupported features.
3. Plan: one scoped milestone with acceptance tests, dependency/license impacts and rollback. Select relevant skills from `.agents/skills`.
4. Implement: typed contracts, small modules, no fake controls, no broad catch-and-ignore, no silent content loss. Preserve originals, source maps, safe output, local-only defaults. Add focused regression fixture.
5. Verify/exercise: `python -m pytest -q`; run targeted tests first, full suite; use actual platform build/visual checks when available. Record exact commands and results. Distinguish unit/integration/E2E and untested platforms.
6. Audit: review diff, security/privacy/licensing, resource limits, accessibility, migrations and performance. Do not weaken tests to pass.
7. Report/release: update matrix, changelog, roadmap and evidence; clearly report gaps. No release or push without user authorization. No production claim without gates.

## Code and repository conventions
Python src layout, type hints on new public interfaces, clear errors, deterministic tests, no globals for production job state, adapters independent of UI. Prefer structured logging without text/secrets. The Rust/TS native shell uses typed IPC, no arbitrary shell/filesystem/network calls. UI command registry, accessible controls, platform-native dialogs. Never load remote assets or execute macros/JS from documents. Use approved dependencies and model weights; no silent cloud use. No proprietary PDFs in fixtures. Do not delete, force-push, reset or rewrite history. Never stage unrelated files. No invented metrics/status or placeholder implementation presented as complete.

## Commands
`python -m pip install -e ".[dev]"` then `python -m pytest -q`; `python run.py` starts local browser dev UI on 127.0.0.1:8765. Do not expose server. See apps/desktop/README.md for native development build commands. Consult docs for target structure; avoid empty placeholder modules.

## Skills
`project-maintenance`, `repo-maintenance`, `architecture-contracts`, `desktop-ui`, `pdf-conversion`, `pdf-editing`, `ocr-layout`, `table-office`, `equations-graphics`, `markdown-editor`, `print-publishing`, `document-security`, `quality-validation`, `performance-workers`, `platform-packaging`, `release-qualification`, `documentation`, `dependency-licensing`, `incident-debugging`, `accessibility`, `integration-api`. Each has specific gates in `.agents/skills/<name>/SKILL.md`. Use explicit invocation if helpful. Skills are guidance, not permission to bypass user approval.
