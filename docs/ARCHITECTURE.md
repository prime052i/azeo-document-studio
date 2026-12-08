# Architecture and technical design

## Decisions (proposed, subject to ADR review)

- Production shell: Tauri 2 + React/TypeScript, native menus/dialogs, platform-specific integrations, Rust orchestrator. The browser baseline uses FastAPI. The 0.3 development shell embeds local React assets and invokes the packaged PDF adapter from Rust. See the [desktop shell decision](decisions/0002-native-shell.md). Do not ship loopback development server as production architecture. Consider PySide6 only after comparing accessibility/printing/deployment and Qt LGPL/commercial obligations.
- PDFium/pypdfium2 for rendering; pypdf for baseline page operations; evaluate QPDF/pikepdf and licensed PDF SDKs for advanced editing. Avoid mandatory AGPL dependencies without policy approval. PDF.js for selectable text layer or viewer if performance/print benchmarks justify it. Rendering and extraction providers must share canonical geometry.
- Python worker process adapters: Docling first, PaddleOCR/Tesseract, optional MinerU/Marker. Model license audit, offline provisioning, checksums and hardware compatibility. MarkItDown for broad office/web input; not sole PDF parser. Native Office conversion optional. Rust service owns task queue, permissions, IPC, storage, isolation and updates.
- Markdown source Monaco or CodeMirror; visual editor ProseMirror/Tiptap; unified parser/AST with lossless source ranges, math KaTeX/MathJax; strict HTML/SVG sanitization. Print pipeline using explicit renderer (Chromium/Typst/PDF generation adapters) after comparison. Avoid arbitrary network fetch from document content.

## Layer boundaries

```
Native shell → Workspace UI / command registry → typed application services
  → document sessions / permissions / history / job manager
  → PDF renderer/editor | Markdown parser/editor | print engine | conversion pipeline
  → provider adapters (PDFium, QPDF, Docling, OCR, Office, typesetter)
  → file store / SQLite / search index / worker supervision / platform APIs
```

UI never accesses raw untrusted file paths or invokes shell strings. Use narrow commands with schema validation, opaque document/job/asset IDs, per-session capabilities. Worker has no network by default, temporary scoped inputs/outputs, memory/CPU/disk limits and kill-on-cancel. IPC via framed JSON or typed RPC over stdio/private socket, protocol version handshake, correlation ID, backpressure, deadline. Binary data via controlled file handles/cache, not base64 in huge JSON. No arbitrary file path from parser output.

The native macOS host launches the frozen adapter using a fixed sandbox profile. Each invocation receives the selected snapshot and operation-specific file grants. A dedicated viewer belongs to each active PDF revision. One-shot jobs share two worker slots and eight waiting positions. Tickets are issued by the host, and a cancellation that wins before publication discards the private result. The scheduler lives in application state. [Implementation and limits](evidence/milestone-0.7.md)

## Repository layout

The current Python application keeps its API in `app.py` and its compatibility entry points in `core.py`. `native_pdf.py` extracts the typed geometry and blocks defined in `document_model.py`. `markdown_package.py` writes their Markdown output and source map. See the [model and worker boundary decision](decisions/0001-native-document-model.md). Incremental target (do not create empty modules or migrate all at once):

```
apps/desktop/{src,src-tauri,tests}
crates/{document-core,command-service,pdf-engine,print-engine,job-manager,storage,security,platform}
src/azeo_document_studio/{document_model,inspection,engines,extraction,reconstruction,serialization,validation,workers,api,cli}
packages/{contracts,design-tokens,ui-components}
tests/{unit,integration,golden,security,performance,e2e,fixtures}
benchmarks/ packaging/{windows,macos} templates/ scripts/ docs/ .agents/skills/ .github/
```

The 0.4 native PDF viewer reuses one PDFium process per viewed tab. The Rust host starts it with a fixed snapshot and exchanges allowlisted viewer commands with a page index and optional tile coordinates. Responses use a four-byte big-endian length followed by JSON or PNG bytes. The host caps frames at 10 MiB and enforces a 120-second response deadline. Closing the tab releases the child. Search text and rendered pages stay local. [Viewer qualification](evidence/milestone-0.4.md)

## Document model

Versioned schema: Document(id, source hash, metadata, revision, page IDs, outline, block graph, assets, links, annotations, forms, history, evidence). Page(id, index, media/crop boxes, rotation, canonical transform, native objects, raster evidence). Block(id, type, source regions, reading edges, content spans, engine/version, confidence nullable, review status, revision). Types: heading, paragraph, list, code, table, formula, figure, caption, footnote, reference, annotation, form, unknown. Typed table stores cells with span, source polygon, display text, parsed value/unit/locale optional; equations retain original crop and candidate LaTeX; asset stores content hash, mime, dimensions, source references, license/ownership metadata. Store page coordinates in PDF points normalized top-left, with explicit affine transform from original PDF user space. Rotated/cropped pages and HiDPI conversions require round-trip tests. Never normalize coordinates by guessing page size.

Represent reading order as directed acyclic graph plus stable serialization order. Preserve original extracted bytes where possible and normalization diffs; distinguish OCR, native text, inferred layout, user edit. Confidence cannot be assumed comparable across engines; calibrate with gold corpus. Unknown is not zero confidence. Support document schema migration with backward reader or backup, semantic version, no destructive migrations without rollback.

## Persistence and command system

SQLite WAL for project metadata, FTS5 or Tantivy after evaluation. Content-addressed immutable source and assets, quotas, garbage collection with reachability, encrypted-at-rest option using platform key store. Avoid secrets in logs. Atomic temp-write/fsync/replace on same filesystem; verify target file before replace, never overwrite signed/original without prompt. Commands implement validate/apply/inverse (or snapshot), transaction, dirty state, user-visible error and undo grouping. External file change detection and conflict dialog. Store view preferences independently of document edits. Autosave to recovery directory, user chooses restore/discard. Project manifest tracks schema, revision, dependency and engine versions.

## Job protocol

States QUEUED → RUNNING → SUCCEEDED/PARTIAL/FAILED/CANCELLED; persistent progress (stage/page/total, not invented percentages); pause/resume at page checkpoints where supported. Cancellation propagates; timeout kills isolated worker, partial outputs quarantined or explicit partial export. Resource scheduler separates render, OCR and bulk conversion, interactive priority, bounded queues and cache. Deduplicate via source hash+engine/profile/version; do not cache secrets or cross user boundaries. Error codes: INVALID_INPUT, UNSUPPORTED, PASSWORD_REQUIRED, RESOURCE_LIMIT, WORKER_CRASH, CANCELLED, LICENSE_UNAVAILABLE, LOW_CONFIDENCE, OUTPUT_INVALID, IO_ERROR. User message safe, diagnostic detail local.

## APIs and data flow

Current API documented in `app.py`; development routes upload/delete/render/extract/export/organize/preview/basic PDF. Production contracts: OpenDocument, GetCapabilities, RenderTile, SearchText, ApplyEdit, Undo, SaveAs, StartJob, JobEvents, CancelJob, GetRegionEvidence, Export, PrintPreview, Print, Sign, VerifySignature. Validate schema, version and authorization at boundary. No broad filesystem endpoints. Publish OpenAPI/JSON schema only for supported local automation interface; default off. MCP tools narrow and read-only by default, write/print/share explicit.

## Platform integration

Windows: MSIX/MSI/installer evaluation, Authenticode, native print spooler, UI Automation, file associations, ARM64 qualification. macOS: signed/notarized universal or architecture-specific DMG, hardened runtime, sandbox entitlements, VoiceOver, native menus, print dialogs, security-scoped bookmarks if sandboxed. No elevated privileges for document operations. Separate driver/service for virtual printer, uninstall and rollback, platform signing review. Updates signed manifest, hash validation, staged rollout, rollback, offline packages.

### Local text library schema 1

The standalone library uses SQLite WAL and FTS5. Its application ID is `0x415A4C42` and its schema version is 1. Every content hash identifies an immutable revision. One transaction inserts its basename, page count and extracted page text. A unique hash under an immediate write transaction makes batch retries and concurrent duplicate imports idempotent. A search yields document IDs and one-based page numbers. Unknown schemas are refused. The opt-in directory holds plaintext. Source PDFs remain outside it and can rebuild the index. No migration of existing Studio documents is required.
