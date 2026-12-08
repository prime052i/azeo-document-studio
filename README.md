# Azeo Document Studio 0.1.0

Local-first document engineering studio for Windows and macOS, with Linux as a development target. This is a working **baseline**, not a commercially qualified Acrobat replacement. The baseline runs in a local browser. An unreleased Tauri desktop shell has been built and exercised on macOS ARM64. [Desktop build and usage](apps/desktop/README.md)

## Run

Python 3.10–3.14, preferably 3.12. From the repository root:

```sh
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python run.py
```

Open http://127.0.0.1:8765 if the browser does not open. Stop with Ctrl+C. Use only trusted PDFs in this development build. Do not expose the port, run as administrator, or deploy as a shared service. The baseline stores uploaded PDFs in a temporary local directory. Shutdown normally cleans the session directory; abrupt termination may leave files behind.

## Implemented

- Native desktop tabs, PDF search and text selection, thumbnails, outline navigation and tiled detail zoom. Markdown supports source, split and visual views with local PNGs, equations and table cells. [Desktop usage](apps/desktop/README.md)
- Searchable PDF copies use optional local English, French or German OCR with positioned text and source evidence. [Usage and provisioning](docs/CONVERSION.md#offline-searchable-pdf)
- Native and browser Markdown packages preserve ruled cell spans. The browser can export merged and continued tables to Excel with a source-page map. [Table export](docs/CONVERSION.md#reconstructed-ruled-tables)
- Supported native equalities export as LaTeX with source crops and editable Office Math in a Word review document. [Formula coverage](docs/CONVERSION.md#native-equations)
- Real PDF page rendering and navigation; native text and heuristic table extraction.
- Markdown authoring, safe basic preview, open/save, browser print, basic text PDF export. Open DOCX, XLSX or PPTX as a Markdown draft. Publish a draft as HTML or EPUB with offline text and tables. [Office import and publishing](docs/CONVERSION.md#office-text-import-and-markdown-publishing)
- PDF → Markdown ZIP containing the source PDF, per-page PNGs, text, tables and a manifest. The versioned document model maps native lines, detected tables and image references to exact Markdown ranges and source-page coordinates.
- PDF → DOCX semantic content or fixed-layout page sections from the native and browser shells; XLSX detected tables; PPTX page images with optional speaker notes or editable native text, rectangles and straight connectors on supported pages. [PowerPoint coverage](docs/evidence/milestone-0.15.md)
- Print setup prepares Letter or A4 sheets for a PDF or Markdown draft. Select page ranges, two-up or booklet layout. Open the sheet PDF in the browser or use the macOS system print panel. [Print coverage](docs/evidence/milestone-0.17.md)
- Edit a supported PDF text run or change the bounds of one image placement. Use **Edit PDF → Edit text or image object** on desktop or **Edit object** in the browser. [Supported objects](docs/evidence/milestone-0.18.md)
- **PDF privacy** creates a separate AES-256 protected PDF or an image-only redacted copy. Preview and add every region before saving. Redacted copies discard all interactive and selectable content. [Privacy coverage](docs/evidence/milestone-0.20.md)
- Fill supported AcroForm text fields, flatten a separate copy, apply a stamp or watermark to a page range, or compress page streams losslessly. [Forms and review](docs/evidence/milestone-0.19.md)
- Native PDF editing supports rotation, crop, reordering, extraction, merge, text notes and highlights with undo/redo and atomic Save As. The browser organizer and local API also produce edited copies.
- The development browser uses a session token, localhost binding and file, page, pixel and session limits.

## Not implemented

Native signed desktop installers, advanced PDF editing, general semantic layout reconstruction, complex figure segmentation, general equation recognition, complex slide reconstruction, certificate signatures and object-preserving redaction, PDF/A, real printer-driver integration, physical printer and Windows print qualification, project persistence, Windows worker containment and commercial accessibility/performance/security qualification. The browser preview blocks image loading. The native editor previews static PNGs from the opened Markdown folder. Exported Markdown packages include page images and link to extracted figure regions when available. Baseline tables may repeat native text. Complex layouts need review in Office exports. Typed Excel profiles parse an explicit locale and retain raw values in a companion sheet. Formula-like text stays literal. Basic PDF export does not implement Markdown tables/math/images. OCR uses separately provisioned local language models.

Install the optional `layout` extra for a native-text reading-order projection in Markdown packages. The macOS shell supports cancellable PDF jobs and scoped worker access. [Worker limits](docs/evidence/milestone-0.7.md) [Layout profile](docs/CONVERSION.md#optional-native-reading-order)

## Verify

```sh
python -m pytest -q
```

Read [master design](docs/MASTER_DESIGN.md), [feature matrix](docs/FEATURE_MATRIX.md), [architecture](docs/ARCHITECTURE.md), [UI/UX](docs/UI_UX.md), [conversion algorithms](docs/CONVERSION.md), [roadmap](docs/ROADMAP.md), [verification](docs/QUALITY_SECURITY.md), [repository maintenance](docs/REPOSITORY_MAINTENANCE.md), and [Codex handoff](docs/CODEX_HANDOFF.md). Start Codex in the repo root; instructions and skills are in `AGENTS.md` and `.agents/skills/`.

### Compare revisions and search a local library

In the browser, open the original PDF, choose **Compare PDF…**, then select the revised PDF. In the native shell, open both PDFs, select the original tab and choose **Compare PDF…**. The report distinguishes page additions and removals, native text changes, page dimensions and changes visible in a 384-pixel preview. Ambiguous page matches require manual review.

The optional command-line library stores searchable PDF text, filenames, hashes and page numbers in a directory you select. The index is plaintext. Opening a document in the studio does not index it. After installing the project, use these commands.

```sh
azeo-library ./review-index init
azeo-library ./review-index add draft.pdf revision.pdf
azeo-library ./review-index search "calibration results"
azeo-library ./review-index list
azeo-library ./review-index forget DOCUMENT_ID
```

Each successful file is committed separately. Rerunning an interrupted batch skips previously indexed content. A revised file receives a new document ID. Forgetting a document removes its search entries and preserves the source PDF. SQLite with FTS5 is required. [Comparison and library evidence](docs/evidence/milestone-0.22.md)
