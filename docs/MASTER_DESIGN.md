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
