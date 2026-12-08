# Repository and project maintenance

## Workflow

Start with `git status --short`, branch, latest commits, open issue and roadmap. Preserve uncommitted user changes. Never reset, force push, delete branches/tags, rewrite history or publish without explicit authorization. Make scoped changes and separate unrelated work. Conventional commits (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`); review diff before staging specific paths. PR includes issue, behavior before/after, test evidence, risks and screenshots for UI. Require review for security-sensitive code, schema migrations and dependency changes.

## Project tracking

Every feature has ID, user story, scope/non-scope, dependencies, owner (unassigned if unknown), acceptance tests, status, evidence and blockers. States PLANNED, IN_PROGRESS, IMPLEMENTED_UNVERIFIED, VERIFIED, BLOCKED, DEFERRED. Update FEATURE_MATRIX and ROADMAP only with evidence. Maintain changelog and ADRs for decisions, not historical rewrites. Weekly review open issues, regressions, dependency advisories, test flakiness and release debt. Prioritize security/data loss, correctness, performance, usability, then expansion. Don't inflate version count to imply work done.

## Repository hygiene

Keep `src` layout, typed interfaces, tests next to fixtures, no generated artifacts/caches/venvs/model weights/confidential PDFs/secrets in git. Avoid empty directories and fake modules. Document build/run commands per platform. Lock dependencies per release with hashes where feasible; automated update PRs reviewed, license and compatibility diff required. Record model weights separately with checksums/terms. Lint/type checking introduced with migration plan; never hide errors via broad ignore. CI matrix Windows/macOS/Linux, Python supported versions, native shell tests when built. Use artifact retention limits and no secret logs. Tag only after release gate; signed releases and rollback.

## Maintenance tasks

Daily/each change: status, run targeted tests, inspect diff, update issue/docs. Before merge: full tests, lint/types, security scans, platform checks, no generated or sensitive files. Release: freeze scope, verify licenses and SBOM, reproduce builds, package/sign/notarize, smoke install/upgrade/uninstall, record hashes, release notes, rollback. Incident: contain, reproduce, preserve logs safely, assess affected versions, patch, regression, disclosure coordinated. Support: actionable issue template, reproducible fixture without secrets, accessibility and platform details, known limitations. Never upload private source documents to CI or external services without permission.
