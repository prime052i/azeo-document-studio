# Milestone roadmap and gates

Each milestone is a target, not a completed release. Versions use SemVer; 0.x may change contracts but migrations must be documented. No artificial version increments. Each milestone needs code, tests, docs, evidence and rollback. 0.1.0 is baseline only.

| Milestone | Scope | Exit gate |
|---|---|---|
| 0.1 | Baseline viewer, Markdown, Office exports | core/API tests, output reopen, documented gaps (Linux run only) |
| 0.2 | Refactor contracts/model, schema, geometry, source maps | Verified on macOS ARM64 with geometry, source-map and legacy re-export tests. [Evidence](evidence/milestone-0.2.md) |
| 0.3 | Native shell Tauri, React design system, menus/dialogs, tabs | macOS ARM64 development build and native smoke exercised, including the [toolbar and editing inspector](evidence/desktop-workspace-redesign.md), [native Mac menu bar](evidence/mac-native-menu-bar.md) and [Focus view](evidence/focus-view.md). The [single-document layout](evidence/mac-document-title.md) uses the native window title. [Document icon registration and Office Open With](evidence/document-associations.md) verified on Mac. Windows gate pending. [Evidence](evidence/milestone-0.3.md) |
| 0.4 | PDF selectable text, thumbnails, outline, search, tile cache | Native macOS selection, search, outline, thumbnails and viewport tiles exercised. Rotated glyph bounds and 100-page navigation measured. [Large PDF qualification](evidence/large-pdf-viewer.md) covers reading mode through 5,000 pages. [Evidence](evidence/milestone-0.4.md) |
| 0.5 | Markdown source/split/WYSIWYG AST, assets/math/tables | Native macOS source/split/visual edits, PNG containment, math, tables, undo and exact Save As bytes exercised. [Evidence](evidence/milestone-0.5.md) |
| 0.6 | PDF annotation and organize, merge/split/crop/rotate | macOS native editing, atomic Save As, undo/redo and independent output reopen exercised. [Evidence](evidence/milestone-0.6.md) |
| 0.7 | Worker isolation, job scheduler, cancellation/recovery | macOS native worker permission, resource, cancellation, crash and timeout checks. Windows containment remains open. [Evidence](evidence/milestone-0.7.md) |
| 0.8 | Native extraction/layout, Docling adapter | Optional offline Docling native-word profile, source-linked spans and two independent W3C ordered comparisons on macOS. Wider layout and multilingual qualification remain open. [Evidence](evidence/milestone-0.8.md) |
| 0.9 | Raster/vector figures, captions, attachment metadata | Raster and captioned vector crops, eligible original JPEGs and attachment metadata verified on a labeled local fixture. [Evidence](evidence/milestone-0.9.md) |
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
| 0.25 | Virtual printer research/OS-specific implementation | macOS local capture service, spooler roundtrip and removal exercised. Windows pending. [Evidence](evidence/milestone-0.25.md) |
| 0.26 | Advanced PDF reflow, layer/vector edit, XFA research | Bounded reflow, painted rectangle edits, simple default OCG visibility and XFA detection. [Fidelity evidence](evidence/milestone-0.26.md) |
| 0.27 | Packaging, signed updates, licensing, performance hardening | installer matrix, SBOM, rollback, security audit |
| 0.28 | Product beta, usability and accessibility qualification | independent reviewers and user tasks, bug triage |
| 1.0 | Qualified production release | all required gates passed; remaining gaps disclosed |

## Next Codex sprint

0.3 has a macOS development bundle with [native Mac command paths](evidence/nitro-mac-26.4/README.md) and an [in-window PDF toolbar](evidence/nitro-mac-26.4/toolbar/README.md). The Windows build, native smoke, keyboard and DPI gates remain pending. The 0.4 viewer has native macOS evidence. The 0.5 native Markdown editor has macOS roundtrip evidence. 0.6 has macOS native editing and output-reopen evidence. 0.7 adds supervised native workers and cancellable jobs on macOS. 0.8 adds an optional offline Docling native-text adapter with source-linked reading order. 0.9 exports figure crops, eligible JPEG resources and attachment metadata. 0.10 adds optional English, French and German OCR and searchable PDF copies. 0.11 reconstructs ruled cells and identifies conservative multipage continuations in Markdown packages and structured Excel exports. 0.12 adds native equation candidates, source crops, LaTeX and editable Office Math for a bounded subset. 0.13 adds semantic and fixed-layout Word profiles in the native shell and browser. Independent rendering passed the Letter-size check. Exact custom-size rendering remains open. 0.14 adds typed Excel export with explicit source locale, original cell evidence and table crops. 0.15 reconstructs simple PowerPoint text and geometry with a full-page fallback. 0.16 imports Office text into Markdown and publishes drafts as HTML and EPUB in both shells. 0.17 composes Letter/A4 single, two-up and booklet sheets and typesets Markdown. macOS print-to-file matched reference pixels. Physical printer qualification remains open. 0.18 adds occurrence-specific text replacement and image positioning. 0.19 adds simple AcroForm filling and flattening, visible stamps and watermarks, and lossless page-stream compression. 0.20 adds AES-256 protected copies and image-only redacted copies with region preview. 0.21 adds an optional PKCS#12 signing profile and reports signed-revision coverage, integrity, explicit trust and offline revocation. [Signature evidence](evidence/milestone-0.21.md) 0.22 adds PDF comparison and a local searchable library with retryable batch indexing. The native comparison GUI gate remains open. [Comparison evidence](evidence/milestone-0.22.md) 0.23 accessibility and archival preflight are scoped for future implementation. The 0.2 work is unreleased. Its worker boundary and rollback procedure are recorded in the [native document model decision](decisions/0001-native-document-model.md).
