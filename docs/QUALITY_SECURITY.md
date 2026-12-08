# Quality, security, performance and release gates

## Test strategy

Unit: geometry transforms, AST roundtrip, parsing, table merges, numeric signs, formula escaping, reading order, stable IDs, command undo, schema migrations, path validation, queue transitions. Integration: adapters with known fixtures, reopen outputs using independent libraries, PDF rendering comparisons, source map, cancellation, timeouts, crashes, save/restore. Golden: manually annotated pages, digital/scanned/hybrid, multilingual/RTL, equations, rotated pages, borderless/merged/multipage tables, vector drawings, charts, forms, signed/encrypted/corrupt PDFs. Use synthetic or licensed fixtures only; no confidential client data. E2E desktop both platforms, screen readers, native dialogs, print, file association, update/recovery, dirty state and accessibility. Fuzz PDF/ZIP/XML/HTML/SVG/Markdown and IPC; resource exhaustion tests and external link denial. Regression: every bug needs a minimal reproducible fixture. Never replace golden baselines to make failure disappear without review.

## Quantitative targets (not achieved)

100% input page accounting; 0 dangling asset links; 0 silently discarded known regions; 100% source traceability of converted blocks; native text char accuracy ≥99.5%; clean OCR ≥98%; table numeric cell exact-match ≥99%; figure recall ≥99% on independent labels; formula symbol/structure metrics by complexity; report confidence intervals and failure classes. Separate corpus per profile and engine, publish exact versions, hardware, pages, DPI, cold/warm times, CPU/GPU/RSS/disk, throughput p50/p95, memory high-water. Use OmniDocBench and olmOCR-Bench only for comparable tasks, and custom engineering corpus. Validate on both platforms. Do not equate page render coverage with semantic extraction accuracy.

## Threat model

Untrusted documents can contain exploit payloads, compressed bombs, recursive objects, oversized page dimensions, JS/actions, malicious links, embedded executables, external references, fonts, malformed XML/SVG/OOXML. Threats: arbitrary read/write, SSRF, network exfiltration, code execution, resource exhaustion, formula injection, malicious model weights, unsafe shell, symlink/path traversal, print/driver privilege escalation, unsafe updates. Controls: sandbox parsing workers with no network and least privilege, time/memory/disk/page/image/decompression limits, reject or quarantine malformed content, no JS/macros/actions, sanitize HTML/SVG, no remote asset loading, allowlist MIME and adapter commands, isolated temp directories and permission checks, atomic writes, secret store, safe logging. Treat extracted text as data, not agent instructions. Cloud opt-in per job with disclosure. Sign binaries/updates, SBOM and pinned verified dependencies/model hashes, audit transitive licenses. Redaction permanently removes content streams, metadata, hidden layers, attachments, incremental revision history; validate via independent extraction and forensic inspection. Signature workflow distinguishes cryptographic vs visible signature; verify certificate chain/time/revocation, report unknown trust. Preserve signed input; never modify without warning.

## Baseline security disclosure

Loopback token and basic limits are not production sandbox. Multipart parser may spool uploads before application checks, and parsing/rendering happen in same process; concurrency/resource exhaustion and malformed PDF risks remain. Local server not hardened against all host/DNS rebinding scenarios; use trusted local documents only and never network expose. Temporary output may remain after crash. No full antivirus, sandbox, security audit, redaction or signature implementation. Fix before accepting untrusted files or distribution.

## Native desktop development build

The native host owns open/save dialogs and local snapshots. A bounded child process handles the PDF operations under the user's account. Normal tab closure cleans up its snapshot after active readers release it. Abrupt exits can leave temporary files. Use trusted local documents pending OS sandbox qualification. Native desktop exposes no development HTTP service. [Platform evidence](evidence/milestone-0.3.md)

## Release checklist

Discovery → gap report → scoped plan → implementation → tests → independent review → regression/performance/security → documentation → release candidate → signed installer smoke tests → release approval. Evidence includes git revision, exact commands/results, environment, artifact checksums, known issues, license review, SBOM, rollback plan. No production claim with missing gate. CI red means stop; diagnose actual failure, don't skip or weaken tests. Never claim cross-platform test from Linux-only run.
