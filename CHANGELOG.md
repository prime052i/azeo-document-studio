# Changelog

## Unreleased

- Added file association icons for PDF, Markdown, Word, Excel and PowerPoint. Finder can open the three Office formats as Markdown drafts in Azeo. [Icons and verification](docs/evidence/document-associations.md)

- The Mac window title shows the active filename and unsaved edits. Document tabs appear when a second document opens, leaving more room for a single PDF or Markdown file. [Mac checks](docs/evidence/mac-document-title.md)

- Added an in-window PDF toolbar on macOS with direct page navigation, markup, forms and review. Narrow windows put additional commands under More. [Toolbar comparison](docs/evidence/nitro-mac-26.4/toolbar/README.md)

- Reorganized the Mac menus around File, Edit, View, Format, Go, Tools and Arrange. Page navigation, nested Word export and annotation commands were exercised through AppKit. [Live Nitro menus, actions and Azeo comparison](docs/evidence/nitro-mac-26.4/README.md)

- Removed the duplicate Home–Help row on macOS. Document commands are in the system menu bar, and the View menu can show the optional toolbar. [Mac screenshot and checks](docs/evidence/mac-native-menu-bar.md)

- The command ribbon starts collapsed. Opening a document puts keyboard focus on the page or editor. Focus view expands the work area for the current tab. [Mac verification](docs/evidence/focus-view.md)

- Added 49 desktop commands across ten menus, a matching in-window task ribbon, and context menus for document tabs and PDF thumbnails. [Mac menu verification](docs/evidence/desktop-task-menus.md)

- Redesigned the desktop workspace with a grouped icon toolbar, collapsible PDF navigation and a right-hand edit inspector. [Mac screenshot and checks](docs/evidence/desktop-workspace-redesign.md)

- The native viewer opens PDFs up to 5,000 pages and 2 GiB. Large files open in reading mode with direct page navigation and current-page Find. [Verification](docs/evidence/large-pdf-viewer.md)

- Desktop PDF errors now identify common input problems and distinguish a rejected operation from an unexpected worker exit.

- Added bounded text reflow, isolated rectangle editing, default PDF layer visibility and read-only XFA identification. [Editing evidence](docs/evidence/milestone-0.26.md)

- Added a macOS virtual PDF printer with a private per-user capture inbox. [Spooler evidence](docs/evidence/milestone-0.25.md)

- Added revision comparison and a local SQLite text library with page-level search and retryable batch indexing. [Comparison and search evidence](docs/evidence/milestone-0.22.md)

- Added optional local PKCS#12 approval signatures and offline PDF signature reports. OpenSSL independently verified the detached CMS signature and signed bytes. [Certificate evidence](docs/evidence/milestone-0.21.md)

- Added image-only redacted copies and AES-256 protected exports in both shells. PDFium independently checked password handling, reader permissions and absence of a text layer on the redacted fixture. [Privacy evidence](docs/evidence/milestone-0.20.md)

- Added AcroForm text filling and flattening, range-selected review marks and lossless compression to both shells. [Form and review evidence](docs/evidence/milestone-0.19.md)

- Added occurrence-specific PDF text and image placement editing in both shells. Supported text uses the original font, and moving a shared image leaves other placements intact. [Object editing](docs/evidence/milestone-0.18.md)

- Added Letter/A4 print sheets, page ranges, two-up and booklet layouts, Markdown report typesetting, and the macOS system print panel. Six system-printed PDF sides matched the reference pixels over the compared areas. [Print evidence](docs/evidence/milestone-0.17.md)

- Added local DOCX, XLSX and PPTX text import to the Markdown editors. HTML and EPUB export the current draft, including unsaved edits. Three independently resaved Office documents produced EPUBs passing EPUBCheck. [Interchange evidence](docs/evidence/milestone-0.16.md)

- Added editable PowerPoint text, rectangles and straight connectors for supported PDF pages. Each slide records its PDF source and preserves reference pixels. [PowerPoint evidence](docs/evidence/milestone-0.15.md)

- Added US and German typed Excel exports with original cell strings, source coordinates, units and table images. Reopened both profiles in Calc and checked the W3C numerical fixture. [Excel evidence](docs/evidence/milestone-0.14.md)

- Added semantic and fixed-layout Word profiles to the native and browser exporters. Reopened editable paragraphs, table merges, Office Math and source references, and compared rendered pages against the PDF. [Word evidence](docs/evidence/milestone-0.13.md)

- Added native formula candidates and source crops to Markdown packages and editable Office Math to a Word formula review. Verified superscripts, subscripts and fractions in independently rendered MathML. [Formula evidence](docs/evidence/milestone-0.12.md)

- Added ruled-table cell geometry, merged ranges and multipage source mapping to Markdown packages and a structured Excel export. All 25 cells in the W3C PDF6 fixture matched its Word source. [Table evidence](docs/evidence/milestone-0.11.md)

- Added local English, French and German OCR for searchable PDF copies. Existing PDF text, page pixels and source files are preserved on the tested scans. [OCR verification](docs/evidence/milestone-0.10.md)

- Markdown packages now link to a figure gallery with rendered crops, captions, eligible original JPEGs and an attachment metadata catalog. [Asset verification](docs/evidence/milestone-0.9.md)

- Added an optional offline Docling reading-order profile to Markdown packages. Both W3C two-column examples matched the order in their authoring documents. [Layout evidence](docs/evidence/milestone-0.8.md)

- Added a macOS sandbox and resource supervision for native PDF workers. Open, edit and Markdown-package export support cancellation, and one-shot requests use a bounded queue. [Worker verification](docs/evidence/milestone-0.7.md)

- Connected PDF editing to the native viewer with region selection, bounded per-tab undo/redo and atomic Save As. Original and merged input files are protected. [Native edit exercise](docs/evidence/milestone-0.6.md)

- Added a local edited-copy API for PDF notes, highlights, crop, rotate, reorder, extraction and merge. Verified annotation placement and reopened edited PDFs. [Page-edit verification](docs/evidence/milestone-0.6.md)

- Added native Markdown split and visual modes, source-mapped edits and undo/redo. Tables, equations and local PNG references can be edited and saved as UTF-8. [Authoring verification](docs/evidence/milestone-0.5.md)

- Added native PDF selection, search highlights, outline navigation, thumbnails and viewport tiles. Measured first visits and cache revisits on a 100-page document. [Viewer verification](docs/evidence/milestone-0.4.md)

- Added a native desktop workspace for PDFs and Markdown with file panels, keyboard menus, document tabs, draft protection and mapped PDF-to-Markdown export. Built and exercised an Apple Silicon application bundle. Windows verification is pending. [Desktop verification](docs/evidence/milestone-0.3.md)

- Added the versioned native document model to Markdown packages. Native text lines, detected tables and page images carry source coordinates and output ranges. The original PDF and legacy page JSON remain available.
- Fixed blank lines between Markdown table rows so detected tables render in the preview. Added extraction and ZIP output budgets.
- Raised the pdfplumber minimum to 0.11.9. Verified the contract and export on macOS ARM64. [Verification record](docs/evidence/milestone-0.2.md)

## 0.1.0 — 2026-12-07
- Initial local browser workspace with PDF page navigation, Markdown editing/preview, basic printing and export.
- Native PDF text/table extraction and portable Markdown ZIP, Word/Excel/PowerPoint baseline outputs.
- PDF page organize API, current-page rotate export, basic session token and limits.
- Product/architecture/UX/conversion/roadmap docs and Codex skills.
- 11 Linux core/API tests passed. No native desktop, OCR, high-fidelity semantic reconstruction, security audit or platform release qualification.
