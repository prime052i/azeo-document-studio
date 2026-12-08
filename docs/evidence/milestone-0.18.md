# 0.18 Editing existing PDF objects

## Scope and acceptance

The page editor currently works with annotations, page organization and OCR. Add a bounded inventory of qualified horizontal, single-run text and isolated image placements. Replace existing text using its original standard font when metrics fit. Change the rectangle of one image occurrence without mutating its shared image resource. Reject clipping, nested transformations and unsupported fonts explicitly. Keep protected forms and signatures read-only. Bind edits to an identified occurrence and source state, using existing revision history and atomic Save As.

Exercise repeated text, shared image occurrences, unsupported fonts and clipping, fit constraints, rotated/cropped pages and independent PDF text and pixel comparisons. Check undo/redo and Save As through the desktop workflow. Reuse the existing PDF stack. Rollback removes these additive edit variants.

## Coverage

The page inventory binds each qualified operation to the page index and source SHA-256. Text replacement is limited to 1–512 printable ASCII characters and the original run's advance width. The supported families use standard Type 1 fonts with explicit WinAnsi or MacRoman encoding. The editor skips text with custom metrics, clipping, marked content, unsupported transformations or complex encoding. Image edits change one axis-aligned placement matrix. The core maps display coordinates through the rotated crop box and writes a fresh page content stream, protecting other pages that share the original stream. Forms, tagged documents and signed inputs require separate workflows. This feature edits visible content and makes no confidential-content removal guarantee.

## Executed checks

- `.venv/bin/python -m pytest -q tests/test_pdf_objects.py` passed four cases covering repeated text, shared images and page streams, clipped content, unsupported font encodings, stale selection, width limits, cropped/rotated pages and authenticated API Save As. PDFium pixel comparisons confined the text change to the edited line and preserved all pixels on the second page.
- `.venv/bin/python -m pytest -q` passed 116 tests with ten optional skips. `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models /tmp/azeo-layout-08-env/bin/python -m pytest -q` passed all 126 tests. Both reported the existing Starlette test-client warning.
- `npm --prefix apps/desktop run build`, six Node tests, ten Rust tests and locked Clippy with all targets and features passed. The change uses existing dependencies.
- `python tests/browser_markdown_smoke.py <port> --objects` exercised Chrome 158.0.8127.108, selected the second of two identical labels, downloaded the edited copy and independently reopened its page text.
- The first native run showed that updating a PDF revision reset the editing tool. The corrected tab preserves its chosen tool across revisions. `caffeinate -i python apps/desktop/tests/run_native.py <smoke-binary> --objects` then passed edit, undo, redo, Save As, output reopen and original-byte checks.
- The extracted Apple Silicon development archive passed `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py <worker> --objects`. PDFium independently read both the original and replaced labels from the frozen worker's edited copy. Archive SHA-256 is `d76e2b493ade58bd9bb9f2620c57bdc34e50d08b1be2d3aef417c96526d2aea9`. Windows remains pending.
