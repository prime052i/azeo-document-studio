# 0.19 Forms, stamps, watermarks and lossless compression

## Scope and acceptance

The current editor protects all forms from ordinary page edits. Implement a separate bounded workflow for simple AcroForm text fields. Inspect names, flags and current values before filling. Validate requested text, keep the original, and reopen the copy to compare stored values with appearances. Flatten only supported forms and compare pixels. Keep signed, XFA and scripted inputs outside this editing profile.

Exercise a visible review stamp, a range-selected watermark and lossless compression against known page text, geometry and rendered pixels. Reuse existing PDF dependencies. Rollback removes the added actions, leaving earlier PDF editing and original documents intact.

## Scope delivered

The browser's **Forms and review** panel and the desktop PDF editing tools support flat, uniquely named, single-line AcroForm text widgets with existing unrotated appearances. The filling profile validates printable ASCII against field length and the supported Helvetica font width. Flattening draws each widget's normal appearance into the page, preserves other annotations and removes the interactive form. Hierarchical, signed, XFA, read-only and scripted form structures are refused by this profile. The viewer initializes AcroForm drawing with an empty JavaScript interface.

Review stamps and watermarks have standard PDF annotation types, printable flags and explicit appearance streams. Range syntax uses the print composer's page selection. Lossless compression rewrites page content streams and keeps the input if the output grows. Existing desktop revision history and atomic Save As apply to all these operations. No dependencies or migrations were added.

## Executed checks

- `.venv/bin/python -m pytest -q tests/test_pdf_forms_review.py` passed five cases covering field updates, flattening, invalid inputs, selected-page marks, source preservation, lossless compression and authenticated API use. On the two-page form, independent PDFium widget rendering versus flattened rendering measured mean RGB error of 0.0553/255 and 0.0266/255. All differences fell within the field text area.
- The authored two-page compression fixture shrank from 10,166 to 2,045 bytes. PDFium returned identical PNG bytes for both pages and extracted text was unchanged.
- The baseline suite passed 121 tests with ten optional skips. The OCR/layout environment passed all 131 tests. Both emitted the existing Starlette test-client deprecation warning. The TypeScript production build and six Node tests passed.
- `python tests/browser_markdown_smoke.py <port> --forms --objects` filled and flattened a two-page form through Chrome 158.0.8127.108, reopened the result, then exercised occurrence-specific editing. Native smoke exposed a shutdown race while the flattened field list was refreshing. The host now cancels queued work and gives active document jobs time to drain at normal exit.
- Eleven native Rust tests and all-target/all-feature Clippy passed, including shutdown admission/cancellation. `caffeinate -i python apps/desktop/tests/run_native.py <smoke-binary> --forms` verified a field edit, flattening, native Save As, source byte preservation, the empty field inventory after flattening and scratch cleanup.
- The extracted Apple Silicon development archive passed deep strict signature verification and `python apps/desktop/tests/check_packaged_worker.py <worker> --forms --objects`. Its SHA-256 is `faf5d09d177caaaba11eb7e804f2d301c711cead8eecfe3ce140e8afc5d0311d`. Windows qualification remains pending.
