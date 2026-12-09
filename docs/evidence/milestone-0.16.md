# 0.16 Office import and offline publishing

## Scope and acceptance

The current editors accept Markdown and the PDF adapters create Office documents. Add a local, read-only DOCX, XLSX and PPTX text import that opens as editable Markdown. Use the OOXML relationship order for worksheets and slides. Preserve cell addresses, formula text and cached values as inert content. Label omitted layout, pictures and objects. Refuse active packages, unbounded expansion and unsupported structures with a visible error. Keep input files intact. Do not start an Office application or follow a document link.

Publish the current Markdown draft as standalone HTML and EPUB 3. Preserve headings, lists, code and tables, with inert references and explicit image placeholders. Exercise imports from each Office family, multipart package ordering, literal content, boundary checks, Markdown save, XHTML/EPUB re-open and browser accessibility. Use the native app's existing worker and host-owned output dialogs where available. Use existing rendering libraries and standard ZIP support. Rollback removes these additive operations and rebuilds the previous worker.

## Implementation and boundaries

The importer uses the existing lxml dependency and standard-library ZIP reader. It reads relationship IDs, package content types and known text elements without invoking Office. Size limits are 32 MiB input, 2,048 ZIP members, 16 MiB per member, 64 MiB total uncompressed content and 200,000 Markdown characters. XML parsing disables network access, external entity resolution and DTD loading, and rejects document types. Macro-bearing packages, embedded objects and encrypted entries are refused. Unsupported visual content is disclosed in the draft. Workbooks expose underlying values, including formulas as text and caches when present. This is a text import of transitional OOXML. Hidden/revision visibility, styles, merged geometry, graphics and date display require comparison with the original.

Both shells can publish the edited draft as HTML or EPUB. Raw HTML stays text. Exported images use labeled placeholders and link destinations stay inert. EPUB navigation links point to headings within the book. The original Office file remains a protected input on desktop. Publication preserves edit state and a subsequent Markdown Save As binds the tab to its new file. No runtime dependency, Office installation or network access was added.

## Executed checks

- `python -m pytest -q tests/test_office_interchange.py` passed six cases. The cases cover all three Office families, explicit worksheet/slide order, values and notes, format mismatch, rejected package entries, inert markup, authenticated import, HTML and EPUB serialization and editor limits.
- `python tests/qualify_interchange.py <soffice> <java> <epubcheck.jar>` exercised independently resaved Writer, Calc and Impress documents using LibreOffice 26.8.3.1. The Calc formula and cached result both survived as visible text. EPUBCheck 5.3.0 reported zero errors and zero warnings on each resulting publication. The QA tools ran from a temporary directory. The EPUBCheck archive SHA-256 was `6c07e68584b2e2ce2f89fe06e1246dfead3eb36b46b340e7d93524f29dcff6c5`. The Temurin 21.0.13.1 JRE archive SHA-256 was `848feb1906c7de79de4f8391636042193fbd46eff86e26299506c4656f62c260`. Both matched upstream release asset digests. [W3C validator](https://www.w3.org/publishing/epubcheck/) · [EPUB 3.3](https://www.w3.org/TR/epub-33/)
- `.venv/bin/python -m pytest -q` passed 100 tests with ten optional skips. The OCR/layout environment passed all 110 tests with the existing Starlette test-client deprecation warning. `npm --prefix apps/desktop run build`, all six Node tests, ten Rust tests and all-target/all-feature Clippy passed.
- `python tests/browser_markdown_smoke.py <port> --office --slides --excel --word --equations --tables --layout --ocr` exercised the three imports and six HTML/EPUB downloads in Chrome 158.0.8127.108. Existing PDF export profiles passed in the same run.
- `caffeinate -i python apps/desktop/tests/run_native.py <smoke-binary> --office` exercised native DOCX import, editing, separate HTML and EPUB Save As, dirty-draft retention, and Markdown Save As on Apple Silicon. The original Office file was byte-identical and all three outputs contained the new measurement.
- The extracted ad-hoc sealed archive passed `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py <worker> --layout --ocr --tables --equations --word --excel --slides --office`. The development archive `apps/desktop/build/Azeo-Document-Studio-0.16-dev-macOS-arm64.zip` has SHA-256 `56b4242291d5488a827c1e660f58bb74bf1a69865499cba14255a4d5ae5de43b`. Native Windows remains pending.

## Mac toolbar build recheck, December 8, 2026

The installed Mac build from `27d739b` opened a standalone Markdown document. **File → Export → HTML…** and **File → Export → EPUB…** both wrote the selected format through the native Save dialog. Independent parsing of the HTML and the EPUB's XHTML recovered both headings, the accented paragraph, both list items and the numeric table cell. The EPUB archive integrity check passed.

The native runner's `--office` case also verified publication of an edited, unsaved draft imported from Word. Its subsequent Markdown Save As check now invokes the Mac menu command by its ID. The earlier test looked for the old capitalization of its toolbar label.

The same `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` runner passed separately with `--word-semantic`, `--word-fixed`, `--excel-us`, `--excel-de` and `--slides`. The runner checked cancellation, reopened the DOCX, XLSX and PPTX outputs, and verified fixture-specific content and original-file retention.
