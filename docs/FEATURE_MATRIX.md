# Capability matrix — Acrobat-class product target

Status: B = baseline implemented, partial or limited as described; P = planned; R = research/SDK/platform dependency. 0.1 baseline entries have Linux core/API evidence unless UI-only. Platform-specific evidence appears on the relevant rows. Commercial-grade is a target, not current status.

| ID | Feature | Status | Acceptance / limitation |
|---|---|---|---|
| PDF-01 | Open/render/navigate | B | PNG pages in browser and native Mac workspace. Native reading mode opens up to 5,000 pages and 2 GiB, with direct page navigation. [Large PDF evidence](evidence/large-pdf-viewer.md) |
| PDF-02 | Zoom/pan/continuous/dual/fullscreen | B | Native fit, width and 200% detail with on-demand tiles and bounded cache. Continuous/dual page and fullscreen pending. |
| PDF-03 | Text select/copy/search | B | Native macOS selection, plain-text copy and literal search with glyph highlights. Reading mode searches the current page. Smaller PDFs support document-wide search. [Evidence](evidence/milestone-0.4.md) |
| PDF-04 | Thumbnails/bookmarks/outline/layers | B | Collapsible thumbnail and outline sidebar with local destinations. [Mac workspace](evidence/desktop-workspace-redesign.md) Simple default layer visibility is editable. Bookmark editing remains pending. |
| PDF-05 | Comments, highlights, shapes, stamps | B | Native editor and local API write standard text notes and highlights. Reopened and rendered on four page rotations. Standard stamps with visible appearances are available. Shape authoring remains pending. [Evidence](evidence/milestone-0.6.md) |
| PDF-06 | Edit existing text and images | B | Replace an isolated ASCII text run within its original standard-font width or move and resize one image placement. Clipped or unsupported content stays read-only. [Evidence](evidence/milestone-0.18.md) |
| PDF-07 | Advanced reflow/vector object editing | B | Wrap supported text into a user-selected box and move or resize isolated painted rectangles. Independent reference pixels matched on the tested pages. [Evidence](evidence/milestone-0.26.md) |
| PDF-08 | Insert/delete/reorder/rotate/extract | B | Native rotate, reorder and extract with revision history and Save As. Browser supports current-page rotation. |
| PDF-09 | Merge, split, crop, resize | B | Native and API workflows append another open PDF, extract selected pages and crop the visible area. Protected forms/signatures and unsupported assembly structures are refused. Resize pending. |
| PDF-10 | Watermark, header/footer, Bates | B | Page-range watermark annotation with an explicit appearance. Header, footer and Bates numbering remain open. |
| PDF-11 | Compress/optimize/repair | B | Lossless page-stream compression returns the smaller copy. Repair and image recompression remain open. |
| PDF-12 | Attachments/portfolios | R | safe extract, no auto execution |
| PDF-13 | Links/actions/bookmark author | P | no dangerous actions by default |
| PDF-14 | AcroForms fill/author/flatten | B | Fill supported single-line AcroForm text widgets and flatten their appearances into page contents. Authoring, other field types and data import/export remain open. [Evidence](evidence/milestone-0.19.md) |
| PDF-15 | XFA and complex interactive forms | R | XFA presence is identified without opening packet streams. Dynamic rendering and authoring remain outside the supported profile. |
| PDF-16 | OCR/searchable PDF | B | Optional local English, French and German selection, searchable copies and per-word position/confidence. Mixed pages, existing text and rotation exercised. Handwriting and general accuracy qualification pending. [Evidence](evidence/milestone-0.10.md) |
| PDF-17 | Encryption/password/permissions | B | Create an AES-256 revision 6 protected copy with distinct user/owner passwords and print/copy permissions. Opening encrypted inputs in the workspace remains pending. |
| PDF-18 | True permanent redaction/sanitize | B | Burn selected rectangles into displayed pixels and rebuild all pages. Output drops searchable text, metadata from the input, attachments and interactive objects. [Evidence](evidence/milestone-0.20.md) |
| PDF-19 | Drawn e-signature | P | distinguish appearance from certificate |
| PDF-20 | Digital signature/certification/validation | B | Optional incremental approval signatures and offline verification with an explicit trust root and CRL. Certification, timestamps and long-term validation remain open. [Evidence](evidence/milestone-0.21.md) |
| PDF-21 | Accessibility tags/reading order | P | PDF/UA evaluation, screen reader |
| PDF-22 | PDF/A, PDF/X, preflight/color | R | external validator, ICC/profile handling |
| PDF-23 | Compare text and visual differences | B | Page alignment, separate native-text and sampled appearance changes, ambiguous matches identified. Chrome and packaged macOS worker exercised. Native UI smoke pending. [Evidence](evidence/milestone-0.22.md) |
| PDF-24 | Scan/import camera and scanner | R | native scanner APIs or imported images |
| MD-01 | Markdown source open/edit/save | B | browser and native source editor, native per-tab undo/redo and Save As |
| MD-02 | Preview headings/tables/code | B | Native safe AST preview with tables, equations and bounded local PNGs. Links stay inert. Browser has basic preview. |
| MD-03 | WYSIWYG/split/outline | B | Source, split, visual text editing, headings and synchronized panes. Edits validate the surrounding syntax tree. [Evidence](evidence/milestone-0.5.md) |
| MD-04 | Math/diagrams/citations | B | Native local MathML rendering and LaTeX editing. Diagram execution and citation processing pending. |
| MD-05 | Visual table and asset editor | B | Edit table cell text, PNG paths and alternative text. Grid restructuring and asset imports pending. |
| MD-06 | Git diff, versions, project library | P | conflict detection and history |
| CV-01 | PDF → Markdown | B | ZIP with native line/table bounds, Markdown ranges, hashed page PNGs and source PDF. macOS ARM64 core/API and Chrome export verified ([evidence](evidence/milestone-0.2.md)) |
| CV-02 | PDF → Word | B | Semantic headings, paragraphs, merged tables, source images and Office Math. Fixed-layout sections preserve source dimensions. Custom paper sizes can round in external renderers. [Evidence](evidence/milestone-0.13.md) |
| CV-03 | PDF → Excel | B | Baseline page sheets and a structured workbook with physical merges, continuation and source mapping. Optional US/German typing preserves raw strings in a cell map and adds source-table crops. [Structures](evidence/milestone-0.11.md) · [Typed values](evidence/milestone-0.14.md) |
| CV-04 | PDF → PowerPoint | B | Editable horizontal text, rectangular fills/outlines and straight connectors on supported pages. Complex pages use a labeled page image. [Evidence](evidence/milestone-0.15.md) |
| CV-05 | PDF → HTML/EPUB/JSON/CSV | B | Extract a Markdown draft in the browser and publish HTML or EPUB. Pictures are labeled references. JSON is included in the Markdown package. CSV remains open. |
| CV-06 | Markdown → PDF | B | basic heading/text PDF or browser print; no math/assets |
| CV-07 | Markdown → DOCX/PPTX/XLSX/HTML/EPUB | B | Standalone HTML and EPUB 3 from the current draft. Markdown to Office remains open. [Publishing evidence](evidence/milestone-0.16.md) |
| CV-08 | Office → PDF and Markdown | B | Local DOCX body, XLSX cell and PPTX slide/notes text imports create Markdown drafts in both editors. Office page rendering to PDF remains open. [Import evidence](evidence/milestone-0.16.md) |
| CV-09 | Legacy Office/ODF/RTF/TXT | R | format and engine support validation |
| CV-10 | Extract original images/vector figures | B | Visible raster and caption-associated vector groups, safe PNG crops and eligible original JPEGs in the Markdown package. Complex segmentation and broader corpus qualification remain open. [Evidence](evidence/milestone-0.9.md) |
| CV-11 | Advanced tables/equations/reading order | B | Optional native single/two-column projection tested against Word and OpenOffice source order. Native ruled cell spans and conservative adjacent-page continuation are available. Native equality, script and simple fraction candidates export to LaTeX and OMML with source crops. Broader mathematical notation and borderless tables remain open. [Formula evidence](evidence/milestone-0.12.md) [Evidence](evidence/milestone-0.8.md) |
| CV-12 | Batch/multi-engine routing/quality report | P | partial/cancel/retry and reproducible manifest |
| PR-01 | Markdown browser print | B | Browser Markdown print plus a paginated PDF preview for the selected paper and layout. |
| PR-02 | Native PDF print/page setup | B | Apple Silicon system print panel and file-only print operation exercised with Letter and A4. Real printers and Windows remain pending. [Evidence](evidence/milestone-0.17.md) |
| PR-03 | N-up/booklet/poster/duplex/trays | B | Single, two-up and padded saddle-stitch booklet ordering. Hardware duplex, trays, poster layouts and spooler recovery remain open. |
| PR-04 | Report templates/PDF publishing | B | Typeset Markdown report with embedded Vera fonts, headings, lists, paginated tables and literal image references. Additional templates and automated numbering remain open. |
| PR-05 | System virtual PDF printer | B | macOS user-specific PDF capture queue, CUPS job delivery and removal exercised. Windows pending. [Evidence](evidence/milestone-0.25.md) |
| APP-01 | Local UI | B | browser shell and local macOS ARM64 development bundle |
| APP-02 | Native desktop UI/tabs/docks/themes | B | Tauri/React tabs, dialogs, light theme and responsive PDF page dock on macOS ARM64. Mac uses [native document menus with nested export, search and OCR commands](evidence/nitro-mac-26.4/README.md) and a [compact PDF toolbar](evidence/nitro-mac-26.4/toolbar/README.md). The [Mac title bar](evidence/mac-document-title.md) shows the active filename and reserves the tab strip for multiple documents. [Focus view](evidence/focus-view.md) expands the document area for the current tab. [Document icons and Open With](evidence/document-associations.md). [Menu coverage](evidence/desktop-task-menus.md) Windows, dark theme and assistive-technology qualification pending. [Evidence](evidence/milestone-0.3.md) |
| APP-03 | Offline library/search/AI-ready package | B | Explicit CLI indexing, page-level FTS search and removal in a local plaintext library. Native library UI, encrypted storage and enterprise policy remain open. [Evidence](evidence/milestone-0.22.md) |
| APP-04 | AI/MCP/REST/plugins | P | optional, consent and scoped capabilities |
| APP-05 | Collaboration/review/shared comments | R | offline first, explicit sync, conflict resolution |
| APP-06 | Signed installs/updates/enterprise deployment | P | platform build/sign/notarization |
| APP-07 | Worker isolation/security/large documents | B | macOS native PDF worker file/network restrictions, bounded queue, cancellation, timeout and recovery exercised. Windows containment, adversarial corpus and distribution qualification remain open. [Evidence](evidence/milestone-0.7.md) |

Missing features are deliberate roadmap items, not hidden behind fake enabled UI. Acrobat online services, proprietary AI/cloud APIs, enterprise rights management and proprietary workflows are not promised without separate research and licensing.
