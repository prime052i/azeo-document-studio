# Azeo Document Studio — consolidated design and Codex specification

Version 0.1.0 • 2026-12-07

## Contents

- Master Design
- Feature Matrix
- Architecture
- Ui Ux
- Conversion
- Quality Security
- Roadmap
- Repository Maintenance
- Codex Handoff
- References

# Azeo Document Studio — master product design

**Revision:** 0.1.0 • December 7, 2026  
**Status:** specification plus baseline implementation; no claim of Acrobat feature parity.

## Product vision

A professional, offline-first desktop document workstation that integrates PDF reading, editing, conversion, OCR, Markdown authoring, Office interchange, printing, prepress, security, collaboration and engineering knowledge extraction. Target Windows 11 x64/ARM64 and supported macOS Apple Silicon/Intel releases; validate Linux separately. Do not clone Adobe branding, copyrighted icons, or proprietary code. Acrobat Pro is a capability benchmark, not a promise of complete parity with every service or subscription. Target engineering professionals, researchers, technical authors, office users and document administrators. Usability for occasional users matters as much as expert controls.

## Product principles

1. Source fidelity: never silently drop a detected region or fabricate content. Preserve source PDF and page/region evidence; every uncertain output carries warnings. A PDF is a fixed-layout description, not the original Word/Excel/PowerPoint source. Perfect editable reconstruction cannot be guaranteed.
2. Local by default: documents, previews, OCR, search and conversions do not leave the workstation. Cloud adapters are separately authorized per task and disclose destination and data.
3. Non-destructive edits: original remains unchanged by default. Atomic saves, explicit overwrite, version history, undo/redo and recovery. Signed files require signature-impact confirmation before modifications.
4. Consistent platform experience: common design tokens with native window management, menus, file dialogs, clipboard, printing, accessibility and keybindings. No browser appearance in production desktop.
5. Honest capabilities: disabled or omitted controls for unavailable functions, supported-format discovery, explicit visual vs editable fidelity, detailed conversion report. No fake success or placeholder UI shipped as feature.
6. Commercial qualification: security, accessibility, packaging, license, reliability and benchmark gates are mandatory. Treat PDF, Office, SVG, HTML, Markdown, fonts, models and attachments as untrusted.

## Product editions and users

No monetization or licensing model is selected. Maintain capability flags independent of paywalls. Reader: navigation and print. Author: editing and conversion. Engineering: equations, matrices, diagrams and source mapping. Administrator: policy, redaction, signing, audit. Accessibility: keyboard, screen reader, reflow and contrast. Enterprise: offline install, policy management, audit retention, signed updates and controlled integrations.

## Workspaces

Home/recent documents, PDF, Markdown, Convert, Organize, OCR, Compare, Print/Publish, Forms, Security/Sign, Accessibility/Preflight, Library/Search, Batch Jobs, Settings. Each tool operates on document context and permission capabilities. One common command registry powers menus, toolbar, command palette, shortcuts and automation. Open several documents with pinned tabs and independent views. Split PDF vs converted document with source synchronization. Support drag/drop, docking, full screen, tab restore, named workspaces and multi-window use. See UI_UX for behavior.

## Required workflows

- PDF → editable Word: choose pages, detect text/style/columns/tables/figures, preserve headers/footnotes; select flowing or fixed-layout reconstruction; preview, flag unresolved regions and export DOCX with styles and accessible structure.
- PDF → Excel: identify tables, map each table to sheet, infer numbers/dates only with explicit locale and confidence, preserve original display text and source cells, handle merged/multipage tables and formula injection, compare totals. Original spreadsheet formulas are generally unrecoverable; never invent them.
- PDF → PowerPoint: one slide per page visual mode; editable objects mode reconstruct text, tables, images and approximate layout; preserve slide size, font substitutions and notes/provenance. Original animations, builds and master themes may not be recoverable.
- PDF → Markdown: document hierarchy, math, lists, tables, graphics, references and annotations; export Markdown and assets with structural JSON, source coordinates and validation. Complex tables use sanitized HTML, formulas LaTeX, figures SVG/PNG. Unknown regions preserved visually and flagged. Portable single-file mode can embed images subject to renderer support.
- Office → PDF/Markdown: use adapters for native installed Office, LibreOffice or compatible engines with explicit fidelity capability; never require Office for baseline. Sandboxed execution, macro-disabled, font substitution report. Include DOCX, XLSX, PPTX, legacy DOC/XLS/PPT as optional conversion and ODF.
- Markdown → PDF/Office/HTML/EPUB: source editor, WYSIWYG, template, page preview and exports; pagination, citations, cross-references, figure numbering and equations. Print output is deterministic with bundled/licensed fonts and declared engine version.
- PDF editing: annotation and page operations first; existing text/image objects later with font fallback, content stream rewriting and layout limitations. True secure redaction differs from drawing a rectangle. Flatten optional, preserve editable annotations otherwise.
- Forms and signatures: author AcroForms, fill, validate, export data, certificate signing and verification with trust and revocation status. Electronic drawn signature is not a cryptographic signature. XFA compatibility is a separate research item.
- Print: native dialog, accurate preview, page range, duplex, booklet, N-up, poster tiling, tray selection and printer capabilities. Virtual printer is separate privileged OS integration.

## Non-functional acceptance (proposed)

Warm startup p95 <2 seconds on reference SSD workstation; first normal PDF page p95 <1 second; UI remains responsive during heavy jobs; 1000-page digital PDF conversion without full-document raster allocation; scrolling 60 fps target on typical hardware; bounded disk/memory and cancellation within 2 seconds for cooperative tasks or worker termination. Benchmark on Windows x64 and Mac ARM64, baseline 16 GB RAM and CPU-only. Accessibility: WCAG 2.2 AA where applicable, native UIA/VoiceOver evaluation, keyboard-only workflow. Security: threat model, sandbox, signed updates, SBOM, dependency audit, no critical unresolved vulnerabilities. Recovery: no silent data loss, atomic output, crash-safe job metadata, resume/cancel behavior. These are targets, not measurements.

## Scope and evidence governance

Feature matrix records implemented/tested/planned/research/blocker status. Every roadmap item links issue, design, commit and actual test evidence. Unsupported formats fail with actionable message. Preserve original bytes where exact appearance matters. Do not claim total extraction coverage based only on detected blocks; measure against independently annotated pages. No redistribution of third-party models or fonts until license review.

See FEATURE_MATRIX, ARCHITECTURE, UI_UX, CONVERSION, QUALITY_SECURITY, ROADMAP and REPOSITORY_MAINTENANCE for binding detailed specifications.


# Capability matrix — Acrobat-class product target

Status: B = baseline implemented, partial or limited as described; P = planned; R = research/SDK/platform dependency. All B entries have Linux core/API evidence unless UI-only noted; no native platform qualification. Commercial-grade is a target, not current status.

| ID | Feature | Status | Acceptance / limitation |
|---|---|---|---|
| PDF-01 | Open/render/navigate | B | PNG pages; UI single PDF, native viewer later |
| PDF-02 | Zoom/pan/continuous/dual/fullscreen | P | smooth tile cache, fit and anchor |
| PDF-03 | Text select/copy/search | P | native ranges, exact highlighting |
| PDF-04 | Thumbnails/bookmarks/outline/layers | P | page and outline navigation, OCG visibility |
| PDF-05 | Comments, highlights, shapes, stamps | P | standard PDF annotations roundtrip |
| PDF-06 | Edit existing text and images | R | licensed fonts, stream correctness, explicit limitations |
| PDF-07 | Advanced reflow/vector object editing | R | supported subset and visual equivalence |
| PDF-08 | Insert/delete/reorder/rotate/extract | B | API reorder/extract/rotate; UI current-page rotation only |
| PDF-09 | Merge, split, crop, resize | P | bookmarks/forms/metadata preservation policy |
| PDF-10 | Watermark, header/footer, Bates | P | ranges, numbering, preview and undo |
| PDF-11 | Compress/optimize/repair | P | quality settings and structural validation |
| PDF-12 | Attachments/portfolios | R | safe extract, no auto execution |
| PDF-13 | Links/actions/bookmark author | P | no dangerous actions by default |
| PDF-14 | AcroForms fill/author/flatten | P | field validation, export/import data |
| PDF-15 | XFA and complex interactive forms | R | supported subset; no arbitrary scripts |
| PDF-16 | OCR/searchable PDF | P | language selection and hidden text alignment |
| PDF-17 | Encryption/password/permissions | P | preserve restrictions, reject unsafe input |
| PDF-18 | True permanent redaction/sanitize | P | independent forensic checks |
| PDF-19 | Drawn e-signature | P | distinguish appearance from certificate |
| PDF-20 | Digital signature/certification/validation | R | trust chain/revocation, timestamps |
| PDF-21 | Accessibility tags/reading order | P | PDF/UA evaluation, screen reader |
| PDF-22 | PDF/A, PDF/X, preflight/color | R | external validator, ICC/profile handling |
| PDF-23 | Compare text and visual differences | P | alignment across changed page counts |
| PDF-24 | Scan/import camera and scanner | R | native scanner APIs or imported images |
| MD-01 | Markdown source open/edit/save | B | basic browser editor, no undo history beyond browser |
| MD-02 | Preview headings/tables/code | B | basic safe preview, images/links disabled |
| MD-03 | WYSIWYG/split/outline | P | loss-aware AST, bidirectional scroll |
| MD-04 | Math/diagrams/citations | P | safe render and references |
| MD-05 | Visual table and asset editor | P | native clipboard, relative assets |
| MD-06 | Git diff, versions, project library | P | conflict detection and history |
| CV-01 | PDF → Markdown | B | text, tables, full-page PNG, ZIP/source/JSON |
| CV-02 | PDF → Word | B | text lines/tables or page images, not faithful layout |
| CV-03 | PDF → Excel | B | detected tables as strings, no original formulas |
| CV-04 | PDF → PowerPoint | B | page images + optional native text notes, not editable slides |
| CV-05 | PDF → HTML/EPUB/JSON/CSV | P | JSON included in MD package only |
| CV-06 | Markdown → PDF | B | basic heading/text PDF or browser print; no math/assets |
| CV-07 | Markdown → DOCX/PPTX/XLSX/HTML/EPUB | P | explicit target semantics and adapter |
| CV-08 | Office → PDF and Markdown | P | safe Office/LibreOffice/MarkItDown adapters |
| CV-09 | Legacy Office/ODF/RTF/TXT | R | format and engine support validation |
| CV-10 | Extract original images/vector figures | P | region render and asset provenance |
| CV-11 | Advanced tables/equations/reading order | P | independent gold labels and review |
| CV-12 | Batch/multi-engine routing/quality report | P | partial/cancel/retry and reproducible manifest |
| PR-01 | Markdown browser print | B | browser dialog only; no platform verification |
| PR-02 | Native PDF print/page setup | P | accurate preview and printer capabilities |
| PR-03 | N-up/booklet/poster/duplex/trays | P | correct imposition and spooler tests |
| PR-04 | Report templates/PDF publishing | P | fonts, pagination, TOC/captions |
| PR-05 | System virtual PDF printer | R | separate signed OS integration |
| APP-01 | Local UI | B | browser shell; Windows/macOS native not built |
| APP-02 | Native desktop UI/tabs/docks/themes | P | design system, platform keybinds and accessibility |
| APP-03 | Offline library/search/AI-ready package | P | local storage, clear history, policy |
| APP-04 | AI/MCP/REST/plugins | P | optional, consent and scoped capabilities |
| APP-05 | Collaboration/review/shared comments | R | offline first, explicit sync, conflict resolution |
| APP-06 | Signed installs/updates/enterprise deployment | P | platform build/sign/notarization |
| APP-07 | Worker isolation/security/large documents | P | resource and fuzz qualification |

Missing features are deliberate roadmap items, not hidden behind fake enabled UI. Acrobat online services, proprietary AI/cloud APIs, enterprise rights management and proprietary workflows are not promised without separate research and licensing.


# Architecture and technical design

## Decisions (proposed, subject to ADR review)

- Production shell: Tauri 2 + React/TypeScript, native menus/dialogs, platform-specific integrations, Rust orchestrator. Current runnable baseline is FastAPI + dependency-free local browser UI; no Rust toolchain present during initial build. Do not ship loopback development server as production architecture. Consider PySide6 only after comparing accessibility/printing/deployment and Qt LGPL/commercial obligations.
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

## Repository layout

Current `src/azeo_document_studio/{core.py,app.py,web/index.html}` works and is tested. Incremental target (do not create empty modules or migrate all at once):

```
apps/desktop/{src,src-tauri,tests}
crates/{document-core,command-service,pdf-engine,print-engine,job-manager,storage,security,platform}
src/azeo_document_studio/{document_model,inspection,engines,extraction,reconstruction,serialization,validation,workers,api,cli}
packages/{contracts,design-tokens,ui-components}
tests/{unit,integration,golden,security,performance,e2e,fixtures}
benchmarks/ packaging/{windows,macos} templates/ scripts/ docs/ .agents/skills/ .github/
```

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


# Commercial-grade UI/UX specification

## Design language

Professional neutral silver-blue, not a copy of Acrobat. Native system typography (Segoe UI on Windows, SF system font on macOS), compact density option; 4 px spacing base, 8/12/16/24 spacing, 4–8 px radius, 1 px borders. Semantic tokens light: canvas #E7EDF3, surface #F7F9FC, border #C4D0DC, text #263849, muted #60758A, accent #235E9B. Dark palette must be separately contrast-tested; no simply inverted page colors. Status colors reserved for warnings/errors/success; also labels/icons. Use licensed consistent line icons. Minimum pointer target 32×32 desktop, 44×44 touch. No tiny unreadable toolbar text. Follow system scaling and reduced motion.

## Desktop layout

Top native menu File/Edit/View/Document/Convert/Tools/Window/Help; toolbar context group with open/save/undo/redo/search and active tool actions. Tab strip for docs; close dirty tab confirmation; middle-click close and drag reordering. Left 240px dock: thumbnails, outline, bookmarks, attachments, layers, search, project tree. Main flexible canvas: page/continuous/dual page, source/edit/preview split; drag divider, maximize pane, synchronized scroll toggle. Right 300px dock: tool options, annotations, properties, validation, extracted blocks, conversion settings. Bottom status: file type, pages, zoom, selection, job progress, source state, warnings. Command palette Cmd/Ctrl+Shift+P. Panels collapse; workspace presets saved; no modal for long-running operations. At 1024px collapse docks; on 4K support crisp rendering and multiple monitors. Canvas prioritized over ornamental ribbon.

## Screen contracts

| Screen | Primary tasks | Required states |
|---|---|---|
| Home | recent, pinned, new PDF/MD, open folder, recover | empty, missing file, recovery, privacy clear |
| PDF | render, select text, search, zoom, navigate, annotations | loading tile, password, corrupt, unsupported font, dirty, signed |
| Organize | thumbnails, range selection, drag reorder, rotate/crop, extract/merge | selection count, undo, destination, overwrite warning |
| Markdown | source/WYSIWYG/split, outline, math/table/image editing | dirty, conflict, parser error, missing asset, unsafe HTML |
| Convert | choose output/profile/pages, estimate, job queue, compare source | engine unavailable, downloading model only on consent, partial, failed, cancelled |
| Layout inspector | source overlays by type, order arrows, edit block/cell | confidence unknown, unresolved, review complete |
| Office export | Word flowing/fixed/visual, Excel sheet mapping/locale, PPT visual/editable | unsupported options disabled with explanation; fidelity report |
| OCR | language, page range, deskew, engine, preview | no language/model, password, scanned/native overlap, low confidence |
| Forms | fields panel, fill/author, tab order, validation | locked/signed, malformed field, required missing |
| Security | password, permissions, redaction, signature verification | permanent destructive confirmation, trust unknown, invalid signature |
| Print | pagination, paper/printer, scale, ranges, duplex, n-up/booklet/poster | no printer, offline, unsupported option, preview pending, spool error |
| Compare | two revisions, text/object/visual overlay, diff navigator | alignment unknown, page missing, filter, export |
| Settings | general, appearance, conversion engines, privacy, performance, updates | policy-controlled, restart required, unavailable backend |

## Interaction details

Search: Ctrl/Cmd+F, match count, next/previous, highlight results, current doc vs library. Zoom: Ctrl/Cmd+wheel, +/- and fit width/page, keep cursor anchor. Native text selection and clipboard use original text ranges. Keyboard navigation PageUp/PageDown/Home/End; escape cancels mode; visible focus ring; announce status without stealing focus. Undo Ctrl/Cmd+Z, redo platform standard. Save Ctrl/Cmd+S, Save As Shift modifier; print Ctrl/Cmd+P; open Ctrl/Cmd+O; preferences Cmd+, on macOS. Distinguish window close vs tab close. Windows supports standard Alt menus, macOS global menu and traffic lights. Right-click context menus adapt to selection; commands same as toolbar and accessible by keyboard.

## Editor requirements

Markdown AST round-trip preserves unsupported syntax or shows loss warning before WYSIWYG transformation. Source mode default for precision; WYSIWYG edits semantic blocks, not generated HTML strings. Live preview debounce, incremental render and safe local asset resolver. Table grid supports rectangular selection, keyboard edit, row/column insert, CSV paste and undo; merged tables use HTML. Equation editor with source and rendered preview, syntax errors plus original crop for converted math. Source sync maps page polygon to block ID and Markdown range; reverse mapping survives edits via stable IDs and revision updates. Drag figure assets, caption/alt text, link references. Do not execute diagram scripts or arbitrary embedded HTML. Print preview independent of editor viewport, shows page breaks and overflow.

## Visual QA

Design tokens/component catalog, state screenshots for each screen, viewport 1024×768, 1440×900, 1920×1080, 4K/200%, light/dark/system, long filenames, RTL/mixed scripts, screen reader and keyboard-only. Use native platform screenshot baselines separately to avoid font/render differences. Test context menus, focus after modal dismissal, resize, multi-monitor DPI, unsaved tab close, invalid path, cancellation and recovery. No pixel-only testing in place of functionality. Commercial UX requires observed user testing: open/search/annotate/convert/review/print without training. Baseline browser UI is only a first working surface; native shell, design system, accessible split view, math, tabs and actual UI E2E not yet implemented.


# Conversion fidelity and algorithms

## Canonical pipeline

1. Validate file magic, limits, password, structural sanity, source hash and immutable copy. Inspect each page (size/crop/rotation, native glyph coverage, image area, drawing density, encoding quality). Classify born-digital/scanned/hybrid/diagram/complex. Native parser remains authoritative for exact available text; OCR region only if needed.
2. Extract native glyphs/spans/font info, images including masks, vector paths, hyperlinks, annotations, forms, attachments and outlines. Normalize geometry using explicit affine transform. Preserve source rendering as reference. Render pages/regions lazily at budgeted DPI (300 default proposed, 600 dense diagram with pixel cap). Never assume embedded raster extraction captures text overlays or vector figures.
3. Layout model identifies columns, headings, paragraphs, lists, captions, tables, formulas, figures and unknown regions. Reconcile with native glyphs using polygon overlap, text alignment, confidence and stable IDs; deterministic fallback sort only for simple pages. Detect repeated headers/footers by cross-page position/text similarity; preserve in model and export profile. Reading order graph, column/spanning block ordering, paragraph continuation, footnotes and references. Avoid deleting meaningful minus signs/hyphens or normalizing engineering units destructively.
4. Table recognition: combine vector ruling intersection graph with text clustering and model cell boxes; infer rows/columns/span; detect continuation by column coordinates/header matching, keep original page references. Preserve raw display strings and blank cells, merged headings, multiline and units. Numeric parse locale-aware with explicit confidence, compare original sign/exponent/decimal; no guessed formulas. Excel strings escaped against formula injection, typed values only by policy. Save cell crops or table image as evidence. Metrics detection IoU, TEDS/GriTS, cell exact-match, sign/units.
5. Equation recognition: identify inline/block/math regions, map native glyphs where reliable; model candidate LaTeX, compare rendered structure/glyphs with crop; validate parser/renderer with strict no-shell policy. Preserve numbering and links. Uncertain math remains image plus candidate flagged, never fabricate. Evaluate normalized exact expression and symbol/structure match; manual review for semantics.
6. Figure reconstruction: native image bytes if complete; otherwise region render including vector and labels; use SVG only if verified equivalent and sanitized, else PNG. Detect multi-panel grouping/captions; retain source region/crop/hash. OCR labels optional, AI descriptions separate and labeled, not substituted for original. Preserve chart graphic; data digitization opt-in with uncertainty. Attachments never auto-execute.
7. Reconcile coverage: map every detected region to exported block, preserved asset or unresolved. Detect duplicates using overlapping geometry and text; do not discard legitimate repeats. Independent human gold samples required to measure missed detections. Review UI allows split/merge/reorder, edit text/cells/math, reject candidate, recrop. Record engine versions and corrections.
8. Serialize target and validate by reopening output, checking structure, relationships, assets and page mapping. Commit atomically only after validation. Partial outputs clearly marked, manifest lists unresolved/warnings. Source and outputs kept distinct.

## Profiles

Fast native, Balanced selective OCR, High Fidelity multi-stage (default when qualified), Scientific formulas/references, Engineering diagrams/numerical tables, Archival source and page evidence. Per-page route overrides, CPU/GPU budgets, offline/model availability; cannot silently switch to cloud. Compare outputs by region and present alternatives; no uncalibrated confidence averaging.

## Target adapters and fidelity contracts

| Target | Editable mode | Visual mode / fallback | Validation |
|---|---|---|---|
| Markdown | AST headings, text, math, tables, links | referenced SVG/PNG crops and unknown page evidence | parse, assets, source map |
| Word | styled runs, sections, native tables/images, footnotes, equations OMML where feasible | fixed layout anchored objects or page images | OOXML reopen, render comparison, page flow |
| Excel | native cells, merge spans, number formats, per-table worksheets, optional raw evidence sheet | image evidence/unknown table warning | cell/row/col counts, exact raw values, formula safety |
| PowerPoint | shapes, text boxes, tables, images, layout coordinate transform | one rendered page per slide, notes | slide count, aspect ratio, clipping, editable object check |
| HTML | semantic HTML with CSS and math | assets/inline safe SVG | sanitized DOM, links, offline render |
| PDF | searchable/reconstructed tagged PDF | original/region rendering, OCR hidden layer | structure, text layer, appearance, accessibility |
| EPUB | chapter structure and assets | layout approximation | EPUB validation |
| JSON/CSV | typed document model/table records | raw evidence | schema and round-trip |

Office input requires independent import adapter: DOCX styles/sections/tables/relationships, XLSX sheet cells/formulas cached values and charts, PPTX slide shapes/master references. LibreOffice headless or installed Office native adapter for rendering after sandbox and licenses; macros disabled, external links not fetched, timeout and no user profile contamination. Proprietary features (animations, formulas, macros, embedded objects, comments, revision tracking) only when explicitly supported. Conversion from PDF cannot recover original Office source semantics. Legacy Office and ODF separate scope. Markdown → Office and HTML through AST/Pandoc or native OOXML adapters with pinned versions; evaluate licensing of executables and templates.

## Export package

`document.md`, `document.json`, `manifest.json`, `source.pdf` optional, `assets/{figures,tables,equations,images}`, `validation/report.json`, `pages/` optional. Relative paths only, content hashes, no traversal, reproducible names, optional chapter files. Standalone .md is allowed but warn if relative assets missing; package default. Source coordinates and page index one-based external; internal zero-based index explicit. Render Markdown with GFM + math + sanitized HTML, not arbitrary code. Office adapter manifest sidecar optional.

## Current baseline gaps

Native text via pdfplumber, tables via default heuristic, page PNG via PDFium; no region/semantic reconstruction, OCR, formulas, isolated asset extraction, reading-order correction or actual confidence. Markdown currently includes full page images in ZIP and detected tables may duplicate text. Word editable text lines and tables (not layout); visual Word includes page images with heading/page break. Excel detected tables only, raw strings. PowerPoint page image plus optional extracted notes (not editable shapes). No validated handling of every PDF feature; retain source. Basic Markdown PDF export prints heading/text only. Next step implement canonical model and native geometry then golden fixtures before adding models.


# Quality, security, performance and release gates

## Test strategy

Unit: geometry transforms, AST roundtrip, parsing, table merges, numeric signs, formula escaping, reading order, stable IDs, command undo, schema migrations, path validation, queue transitions. Integration: adapters with known fixtures, reopen outputs using independent libraries, PDF rendering comparisons, source map, cancellation, timeouts, crashes, save/restore. Golden: manually annotated pages, digital/scanned/hybrid, multilingual/RTL, equations, rotated pages, borderless/merged/multipage tables, vector drawings, charts, forms, signed/encrypted/corrupt PDFs. Use synthetic or licensed fixtures only; no confidential client data. E2E desktop both platforms, screen readers, native dialogs, print, file association, update/recovery, dirty state and accessibility. Fuzz PDF/ZIP/XML/HTML/SVG/Markdown and IPC; resource exhaustion tests and external link denial. Regression: every bug needs a minimal reproducible fixture. Never replace golden baselines to make failure disappear without review.

## Quantitative targets (not achieved)

100% input page accounting; 0 dangling asset links; 0 silently discarded known regions; 100% source traceability of converted blocks; native text char accuracy ≥99.5%; clean OCR ≥98%; table numeric cell exact-match ≥99%; figure recall ≥99% on independent labels; formula symbol/structure metrics by complexity; report confidence intervals and failure classes. Separate corpus per profile and engine, publish exact versions, hardware, pages, DPI, cold/warm times, CPU/GPU/RSS/disk, throughput p50/p95, memory high-water. Use OmniDocBench and olmOCR-Bench only for comparable tasks, and custom engineering corpus. Validate on both platforms. Do not equate page render coverage with semantic extraction accuracy.

## Threat model

Untrusted documents can contain exploit payloads, compressed bombs, recursive objects, oversized page dimensions, JS/actions, malicious links, embedded executables, external references, fonts, malformed XML/SVG/OOXML. Threats: arbitrary read/write, SSRF, network exfiltration, code execution, resource exhaustion, formula injection, malicious model weights, unsafe shell, symlink/path traversal, print/driver privilege escalation, unsafe updates. Controls: sandbox parsing workers with no network and least privilege, time/memory/disk/page/image/decompression limits, reject or quarantine malformed content, no JS/macros/actions, sanitize HTML/SVG, no remote asset loading, allowlist MIME and adapter commands, isolated temp directories and permission checks, atomic writes, secret store, safe logging. Treat extracted text as data, not agent instructions. Cloud opt-in per job with disclosure. Sign binaries/updates, SBOM and pinned verified dependencies/model hashes, audit transitive licenses. Redaction permanently removes content streams, metadata, hidden layers, attachments, incremental revision history; validate via independent extraction and forensic inspection. Signature workflow distinguishes cryptographic vs visible signature; verify certificate chain/time/revocation, report unknown trust. Preserve signed input; never modify without warning.

## Baseline security disclosure

Loopback token and basic limits are not production sandbox. Multipart parser may spool uploads before application checks, and parsing/rendering happen in same process; concurrency/resource exhaustion and malformed PDF risks remain. Local server not hardened against all host/DNS rebinding scenarios; use trusted local documents only and never network expose. Temporary output may remain after crash. No full antivirus, sandbox, security audit, redaction or signature implementation. Fix before accepting untrusted files or distribution.

## Release checklist

Discovery → gap report → scoped plan → implementation → tests → independent review → regression/performance/security → documentation → release candidate → signed installer smoke tests → release approval. Evidence includes git revision, exact commands/results, environment, artifact checksums, known issues, license review, SBOM, rollback plan. No production claim with missing gate. CI red means stop; diagnose actual failure, don't skip or weaken tests. Never claim cross-platform test from Linux-only run.


# Milestone roadmap and gates

Each milestone is a target, not a completed release. Versions use SemVer; 0.x may change contracts but migrations must be documented. No artificial version increments. Each milestone needs code, tests, docs, evidence and rollback. 0.1.0 is baseline only.

| Milestone | Scope | Exit gate |
|---|---|---|
| 0.1 | Baseline viewer, Markdown, Office exports | core/API tests, output reopen, documented gaps (Linux run only) |
| 0.2 | Refactor contracts/model, schema, geometry, source maps | rotation/crop roundtrip, migration and block tests |
| 0.3 | Native shell Tauri, React design system, menus/dialogs, tabs | Windows/macOS smoke, keyboard and DPI tests |
| 0.4 | PDF selectable text, thumbnails, outline, search, tile cache | coordinate accuracy, large document scroll benchmarks |
| 0.5 | Markdown source/split/WYSIWYG AST, assets/math/tables | loss-aware roundtrip, sanitization, undo and source sync |
| 0.6 | PDF annotation and organize, merge/split/crop/rotate | reopen/visual comparison, atomic save/undo |
| 0.7 | Worker isolation, job scheduler, cancellation/recovery | crash/timeout/resource/permission tests |
| 0.8 | Native extraction/layout, Docling adapter | independent labeled corpus, provenance coverage |
| 0.9 | Raster/vector figures, captions, attachment metadata | region recall and visual comparison |
| 0.10 | OCR and searchable PDF | multilingual CER, no duplicate text layer |
| 0.11 | Advanced table reconstruction | merged/multipage/numerical fixtures |
| 0.12 | Formula recognition and LaTeX/OMML | symbol/structure tests, fallback evidence |
| 0.13 | Word semantic and fixed-layout reconstruction | OOXML reopen, rendering and editability benchmark |
| 0.14 | Excel typed cells, sheet mapping, evidence | exact values/units, injection tests |
| 0.15 | PowerPoint editable shape reconstruction | editable shape counts, slide geometry/appearance |
| 0.16 | Office import, MD/HTML/EPUB export | adapter availability/license, safe macros/links, roundtrip |
| 0.17 | Print preview, native dialogs, templates, PDF typesetting | physical printer matrix, page ranges/duplex/booklet |
| 0.18 | PDF text/image editing and object tools | font fallback, clipping, rendering regressions |
| 0.19 | Forms, stamps, watermarks, compression | form roundtrip/flatten, quality and size tests |
| 0.20 | Encryption, true redaction, permissions | forensic independent checks, no hidden content |
| 0.21 | Certificate signatures and verification | trust/revocation/invalid cases, signed edit warnings |
| 0.22 | Compare, indexing, document library, batch | alignment tests, search latency, privacy, recovery |
| 0.23 | Accessibility, PDF/A and preflight | validators, UIA/VoiceOver, tag structure |
| 0.24 | Enterprise policies, integrations, MCP | least privilege, offline mode, explicit write consent |
| 0.25 | Virtual printer research/OS-specific implementation | signed driver/service, spooler tests, uninstall/rollback |
| 0.26 | Advanced PDF reflow, layer/vector edit, XFA research | explicit supported subset and fidelity benchmark |
| 0.27 | Packaging, signed updates, licensing, performance hardening | installer matrix, SBOM, rollback, security audit |
| 0.28 | Product beta, usability and accessibility qualification | independent reviewers and user tasks, bug triage |
| 1.0 | Qualified production release | all required gates passed; remaining gaps disclosed |

## Next Codex sprint

0.2: split monolithic core into adapters behind stable contracts, preserve existing API and tests, add typed page geometry/block/asset model and canonical serializer, fixtures for rotated/cropped PDFs and page images; implement source-to-output mapping for native blocks. Add input/output limits and explicit errors; design worker isolation ADR before installing heavyweight models. Do not simultaneously build native shell and all OCR features. Use acceptance tests and update matrix. 0.3 native shell can follow with UI contracts and actual platform build evidence. Prioritize isolation before untrusted parsing.


# Repository and project maintenance

## Workflow

Start with `git status --short`, branch, latest commits, open issue and roadmap. Preserve uncommitted user changes. Never reset, force push, delete branches/tags, rewrite history or publish without explicit authorization. Make scoped changes and separate unrelated work. Conventional commits (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`); review diff before staging specific paths. PR includes issue, behavior before/after, test evidence, risks and screenshots for UI. Require review for security-sensitive code, schema migrations and dependency changes.

## Project tracking

Every feature has ID, user story, scope/non-scope, dependencies, owner (unassigned if unknown), acceptance tests, status, evidence and blockers. States PLANNED, IN_PROGRESS, IMPLEMENTED_UNVERIFIED, VERIFIED, BLOCKED, DEFERRED. Update FEATURE_MATRIX and ROADMAP only with evidence. Maintain changelog and ADRs for decisions, not historical rewrites. Weekly review open issues, regressions, dependency advisories, test flakiness and release debt. Prioritize security/data loss, correctness, performance, usability, then expansion. Don't inflate version count to imply work done.

## Repository hygiene

Keep `src` layout, typed interfaces, tests next to fixtures, no generated artifacts/caches/venvs/model weights/confidential PDFs/secrets in git. Avoid empty directories and fake modules. Document build/run commands per platform. Lock dependencies per release with hashes where feasible; automated update PRs reviewed, license and compatibility diff required. Record model weights separately with checksums/terms. Lint/type checking introduced with migration plan; never hide errors via broad ignore. CI matrix Windows/macOS/Linux, Python supported versions, native shell tests when built. Use artifact retention limits and no secret logs. Tag only after release gate; signed releases and rollback.

## Maintenance tasks

Daily/each change: status, run targeted tests, inspect diff, update issue/docs. Before merge: full tests, lint/types, security scans, platform checks, no generated or sensitive files. Release: freeze scope, verify licenses and SBOM, reproduce builds, package/sign/notarize, smoke install/upgrade/uninstall, record hashes, release notes, rollback. Incident: contain, reproduce, preserve logs safely, assess affected versions, patch, regression, disclosure coordinated. Support: actionable issue template, reproducible fixture without secrets, accessibility and platform details, known limitations. Never upload private source documents to CI or external services without permission.


# Codex handoff

Open repository root in Codex. Read `AGENTS.md`, README, master design, architecture, roadmap, feature matrix and quality/security. Skills discovered from `.agents/skills/<name>/SKILL.md` (uppercase singular). Invoke `$project-maintenance`, `$repo-maintenance`, `$pdf-conversion`, etc. Skills complement AGENTS, not enforce tool permissions. Keep changes small, evidence-based and compatible with existing functionality. Never run destructive git actions or upload confidential documents.

Suggested first prompt:

> Read AGENTS.md and docs/ROADMAP.md. Use $project-maintenance, $architecture-contracts, $pdf-conversion, $quality-validation and $repo-maintenance. Inspect current repo and run existing tests. Implement milestone 0.2 incrementally: versioned canonical document model, typed page geometry, native extraction with block provenance and source mapping, adapters preserving baseline API. Add rotated/cropped PDF and source coverage regression fixtures. Do not claim OCR/layout or platform support without verification. Run targeted and full tests, report evidence, update FEATURE_MATRIX, CHANGELOG and ROADMAP status. Do not commit/push or install heavyweight models without permission. Report blockers and next action.

Suggested later prompts: native desktop milestone uses `$desktop-ui`, `$platform-packaging`; OCR `$ocr-layout`, tables `$table-office`, math `$equations-graphics`; print `$print-publishing`; security `$document-security`; release `$release-qualification`. For each milestone write discovery, gap, plan, implementation, verification, exercise, audit, report and release gate. If blocked, deliver safe partial work with explicit missing prerequisites.

## Baseline evidence

Linux container, Python 3.13.5; `python -m pytest -q`: 11 passed. Test fixtures generated locally with ReportLab, reopen PDF/DOCX/XLSX/PPTX and verify basic contents. No browser E2E, native Windows/macOS build, dependency audit, OCR benchmark, security fuzzing, printer test or installer. No Cargo in environment. See README and QUALITY_SECURITY. Existing package metadata uses version ranges, not a lockfile. Next qualify supported dependency versions and generate platform locks.


# Research and reference register

Use current official docs and pinned versions before implementation. Links are research starting points; model licenses and platform compatibility require explicit re-verification.

- Adobe Acrobat product capability reference: https://www.adobe.com/acrobat/features.html
- PDFium bindings: https://pypi.org/project/pypdfium2/ ; https://github.com/pypdfium2-team/pypdfium2
- pypdf: https://pypdf.readthedocs.io/
- PDF.js: https://github.com/mozilla/pdf.js
- QPDF: https://github.com/qpdf/qpdf ; pikepdf: https://github.com/pikepdf/pikepdf
- Microsoft MarkItDown: https://github.com/microsoft/markitdown
- Docling: https://github.com/docling-project/docling
- MinerU: https://github.com/opendatalab/MinerU
- Marker: https://github.com/datalab-to/marker
- PaddleOCR: https://github.com/PaddlePaddle/PaddleOCR
- Tesseract: https://github.com/tesseract-ocr/tesseract
- olmOCR: https://github.com/allenai/olmocr
- OmniDocBench: https://github.com/opendatalab/OmniDocBench
- Pandoc: https://pandoc.org/MANUAL.html
- Tauri: https://v2.tauri.app/ ; Qt/PySide alternative: https://doc.qt.io/qtforpython-6/
- CommonMark: https://commonmark.org/ ; GFM: https://github.github.com/gfm/
- PDF Association: https://pdfa.org/ ; veraPDF: https://verapdf.org/
- Codex skills: https://learn.chatgpt.com/docs/build-skills ; https://github.com/openai/skills
- Python OOXML writers: https://python-docx.readthedocs.io/ ; https://openpyxl.readthedocs.io/ ; https://python-pptx.readthedocs.io/

Licensing: audit PDFium and bindings, Qt LGPL/GPL/commercial terms if chosen, PyMuPDF AGPL/commercial if considered, OCR/model weights separately from code, fonts, bundled executables, OS SDKs. Do not assume MIT for entire product because MarkItDown is MIT. No project license chosen; owner must decide before public distribution.
