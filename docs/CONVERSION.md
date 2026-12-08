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

Native text via pdfplumber, tables via default heuristic, page PNG via PDFium; no region/semantic reconstruction, OCR, formulas, isolated asset extraction, reading-order correction or actual confidence. Markdown currently includes full page images in ZIP and detected tables may duplicate text. Word editable text lines and tables (not layout); visual Word includes page images with heading/page break. Excel detected tables only, raw strings. PowerPoint page image plus optional extracted notes (not editable shapes). No validated handling of every PDF feature; retain source. Basic Markdown PDF export prints heading/text only. The unreleased native model adds line and table bounds plus page-image provenance. Semantic region detection and reading-order correction remain planned.

## Reading a mapped package

Follow `manifest.json` → `document_model` for the schema 1.0.0 sidecar. Page numbers start at one. Within a page each block has a document-local ID and a bounding box in the form [left, top, right, bottom], measured in PDF points from the top left of the rotated media/crop intersection. Native content can fall outside that intersection. The per-page warnings identify this case.

The geometry record gives the original PDF boxes, rotation, user unit, visible width and height, and six transform coefficients. Given [a, b, c, d, e, f], a PDF point (x, y) maps to (a·x + c·y + e, b·x + d·y + f). Scale page coordinates by the recorded image dimensions divided by the visible page dimensions to locate them on the PNG.

Decode `document.md` as UTF-8 and slice its Unicode code points using each half-open `markdown_range`. A native line maps to its literal text, a detected table to its Markdown table, and a page image to its link. The image record includes its archive path, MIME type, pixel dimensions and SHA-256. The sidecar records extraction and rendering library versions. Its field types and required properties are defined in the [JSON Schema](schemas/document-model-1.0.0.json). Re-exporting the source PDF from a 0.1 archive produces a mapped package. User edits to an older archive stay in that archive.

## Optional native reading order

Install the `layout` extra and choose **Markdown package with native reading order** in the development browser UI. Its API uses `/api/documents/{id}/export/md?mode=layout`. A native shell with a layout-enabled adapter offers **Include reading order** beside the export button.

The package includes `reading-order.md` and `native-layout.json`, linked from `manifest.json`. Read each page's method and review reason. Each inferred line references the Docling word IDs, text and bounds in the same page record. A source-order fallback references the original lines in `document-model.json`. Markdown ranges count Unicode code points in the reading-order file. Coordinates use the visible rotated page in points. Pages without native text link to the saved page image. Layout classification currently covers horizontal native words with simple single-column or two-column flow. Table structure, model-based semantic regions, clipping interpretation and OCR need further qualification. [Corpus and compatibility evidence](evidence/milestone-0.8.md)

## Figure gallery and attachment metadata

Markdown exports from the browser and native worker link to `figures.md` when regions are available. The manifest names `document-assets.json`. Each figure records native drawing/image references, its canonical page bounds, its integer rectangle within the saved page PNG, its SHA-256 and the caption's native line ID when one can be associated. A full-page placement can reference the existing page PNG. Eligible native RGB or grayscale JPEGs are stored once by content hash. The rendered PNG preserves visible compositing and text overlays. Read per-page warnings for unresolved regions and resource limits. A package-size warning reports when the supplemental catalog was omitted to preserve the original and page evidence.

Attachment entries describe the document name tree, catalog/page associations and file-attachment annotations. Original names and descriptions appear as data in JSON. The writer generates all archive paths. The retained source PDF includes the original attachments. [Catalog schema](schemas/document-assets-1.0.0.json) [Qualification](evidence/milestone-0.9.md)

## Offline searchable PDF

In the desktop PDF editor, choose **Recognize text**, select the language and apply. Use Find to review the recognized words on the page, then **Save edited PDF as…**. Undo returns to the preceding revision. In the development browser, choose a **Searchable PDF** language in the export menu. Choices appear when the matching verified model and Tesseract binding are installed.

For local development install the `ocr` extra. Provision `eng.traineddata`, `fra.traineddata`, `deu.traineddata` and the upstream `LICENSE` from the pinned model tree, and set `AZEO_OCR_MODELS` to that local directory. The application checks each language file against its compiled SHA-256 and performs recognition offline. The native development build can include the models using `python apps/desktop/engine/build.py --ocr-models /path/to/tessdata --layout`. [Pinned model files](https://github.com/tesseract-ocr/tessdata_fast/tree/65727574dfcd264acbb0c3e07860e4e9e9b22185) · [Expected hashes](../src/azeo_document_studio/ocr_models.py)

The adapter recognizes visible page content at 300 dpi. On mixed pages it masks regions outside the placed images and words that already have PDF text. The saved copy retains its source graphics and includes an invisible search layer. Each generated Form has a compressed JSON stream under `/AzeoOCREvidence` with the input PDF hash, page, engine, model, language, word bounds in display points and raw Tesseract confidence. Review uncertain words against the retained page image. Recognition currently covers upright Latin print and words representable in the selected PDF font encoding. Complex layouts, severely skewed scans, handwriting and non-Latin scripts need separate qualification. [Measurements and limits](evidence/milestone-0.10.md)

## Reconstructed ruled tables

In the browser, choose **Excel with reconstructed tables**. Each inferred table gets a worksheet. The Sources sheet maps each fragment to its PDF page, visible bounds, row interval and repeated header count. Merged cells use native Excel ranges. The export writes displayed values as text, including signs, leading zeroes, units and strings beginning with an equals sign. Inspect the source before interpreting an inferred continuation.

The ordinary native and browser Markdown packages include `table-structure.json` for detected tables. The manifest links to its versioned schema representation. It distinguishes genuinely blank cells from slots covered by a spanning cell. Its zero-based row and column indices refer to the source fragment, and PDF page numbers start at one. Irregular ruled tables retain the extracted rows and a review reason. [Table qualification](evidence/milestone-0.11.md) · [Table structure schema](schemas/table-structure-1.0.0.json)

## Native equations

Markdown packages include an equation index when the native parser finds supported regions. Each candidate links its LaTeX to a crop, a page number, a rectangle in visible page points and the exact Markdown character range. The current subset covers horizontal native equalities, simple subscripts/superscripts, selected Greek and operator symbols, and a single ruled fraction. The engine records an unresolved region when it encounters unsupported notation. Captioned raster equations retain their picture for manual transcription. A rotated or over-budget page retains its full-page evidence and a review message.

The browser export **Word formula review** creates a formula companion with source crops and editable Office Math for recognized candidates. Compare each candidate with its crop before use. Uncaptioned scans, matrices, integrals and nested expressions require further work. [Formula verification](evidence/milestone-0.12.md) · [Equation map schema](schemas/equations-1.0.0.json)

## Word reconstruction profiles

Choose **Editable Word** or **Fixed-layout Word** in the native export format menu. The development browser exposes the same profiles. Editable Word infers headings and paragraphs, reconstructs native table merges, includes recognized equations and adds the original page rendering for comparison. Complex layouts may require edits. Fixed-layout Word puts the rendered page at its original physical size in a Word section. Its content is a page image. Each profile includes a bookmark-based XML source map inside the DOCX. Independent rendering passed the exact raster-size check on US Letter. The renderer rounded two custom-size page rasters by one pixel. [Word reconstruction evidence](evidence/milestone-0.13.md)

## Typed Excel profiles

Select **Typed Excel · US locale** or **Typed Excel · German locale** for native Excel numbers and dates. Choose the locale used in the source PDF. For example, the displayed value `+2.500` means 2.5 in the US profile and 2500 in the German profile. Both preserve the original text in **Cell evidence**. Each row maps a workbook cell to its PDF coordinates, unit and table. **Table images** provides source crops. The string-only workbook remains available in the browser. [Excel qualification](evidence/milestone-0.14.md)

## Editable PowerPoint slides

Choose **Editable PowerPoint** on desktop or **PowerPoint with editable shapes** in the browser. Horizontal text in supported font families, solid rectangles and straight connectors retain their painting order. Each output uses a common slide canvas. Pages with complex artwork, clipping, images or unsupported text use a reference image with a reason in the notes. The PPTX includes source-page images and a shape map in `customXml/azeo-slide-map.xml`. [PowerPoint exercise](evidence/milestone-0.15.md)

## Office text import and Markdown publishing

On desktop, open a DOCX, XLSX or PPTX through **Open document**. In the browser, choose **Import Office**. Word body paragraphs, supported heading styles and table-cell text are included. Excel shows sheet names and cell addresses, original scalar strings, formula text and available cached values. Dates formatted from serial numbers retain their underlying number. PowerPoint preserves slide order, shape text and speaker notes. Compare the original when formatting, images, charts, revisions, headers or hidden content matter. The importer reads package XML locally. It rejects macro-enabled formats and embedded objects.

Select HTML or EPUB under **Publication format** and choose **Export Markdown**. The output includes draft edits, headings, lists, code and tables. Image references become labeled text, and link destinations remain visible and inactive. EPUB includes a contents list linked to its headings. Use **Save Markdown** in the browser or **Save as** on desktop for the editable source. To publish PDF text from the browser, use **Extract Markdown**, review the draft, then export. The Markdown ZIP remains available when page images are required. [Interchange exercise](evidence/milestone-0.16.md)
