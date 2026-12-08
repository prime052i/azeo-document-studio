# Native large PDF viewing on macOS ARM64

The previous installed worker rejected a generated 1,020-page, 478,310-byte document with status 10 (processing page limit). Adding a 64 MiB attachment produced status 8 (processing byte limit). Both failures occurred during open, before the viewer received a page request.

The native viewer now accepts up to 5,000 pages and 2 GiB. The host copies the selected file into a private snapshot in cancellable 1 MiB chunks. PDFium opens the snapshot by path. The webview requests individual pages and mounts at most 24 thumbnail buttons in large-document reading mode. Current-page Find uses the selectable text layer. Editing, conversion and print preparation retain their 100-page and 50 MiB processing budgets. Existing worker memory, raster and cache limits still apply. No dependency or data migration was required.

## Verification

All documents were generated locally. The largest test file had a 64 MiB attachment and 5,000 numbered text pages. The byte-limit rejection used a sparse file one byte over 2 GiB. Opening a full 2 GiB PDF and running the native Windows build remain unverified.

| Command | Result |
|---|---|
| `.venv/bin/python -m pytest -q tests/test_desktop_engine.py` | 9 passed, including both viewer limits, distant pages and encryption with user and owner passwords |
| `.venv/bin/python -m pytest -q` | 140 passed, 14 optional tests skipped |
| `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models /tmp/azeo-layout-08-env/bin/python -m pytest -q` | 154 passed |
| `npm --prefix apps/desktop run build` and `node --test apps/desktop/tests/*.test.mjs` | TypeScript and Vite build passed, 6 frontend tests passed |
| `cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol` | 11 host tests passed |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --large-pdf` | Native webview rendered page images and selectable text for pages 1, 510, 1,020, 2,500 and 5,000. Find matched on page 5,000. Opening a 5,001-page PDF displayed the limit and preserved the open tab. Source bytes and temporary-directory cleanup passed. |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --pdf-edits` | Small PDF rotation, undo/redo, crop, annotations, reorder, merge and Save As passed |
| `.venv/bin/python apps/desktop/tests/check_packaged_worker.py "/Applications/Azeo Document Studio.app/Contents/MacOS/azeo-engine" --large-pdf` | Installed worker checked rendering and text on first, middle and final pages of 1,020- and 5,000-page PDFs, and rejected page count 5,001 |

Built the worker with `/tmp/azeo-layout-08-env/bin/python apps/desktop/engine/build.py --layout --signing --ocr-models /tmp/azeo-ocr-10-models`. The local macOS bundle passed the packaged advanced-edit check and `codesign --verify --deep --strict`. The development archive SHA-256 is `2bd02276094d948ffe95a4232309cf4553b24d0ea5d385491382400d71d6d93d`. For local rollback, the preceding bundle is in `apps/desktop/build/Azeo-Document-Studio-0.26-dev-macOS-arm64.zip`.
