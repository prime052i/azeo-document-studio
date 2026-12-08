# PDF annotations and page organization

## Scope and acceptance

At be97f64 the browser can emit selected and rotated pages, and the native shell views immutable PDFs. Add a local page organizer and standard PDF annotations with undo, a rendered preview and atomic Save As. Work from private snapshots. Preserve visible page content and existing document structures within the supported subset. Reject a requested transformation when it would discard an unhandled form, signature, navigation or metadata structure. Never describe cropping or an annotation as permanent redaction.

Use synthetic fixtures for rotation, crop, reordered and extracted pages, multiple input documents, existing bookmarks and annotations. Reopen output in independent PDFium, compare visible positions and text, and inspect standard annotation dictionaries with pypdf. Verify original bytes on success, invalid operations, cancellation and undo. Keep the Windows gate pending. No new licensed PDF SDK is required for this increment. A revert and rebuild restores the prior viewer and leaves source PDFs intact.

## Local adapter and API

Authenticated `POST /api/documents/{id}/edited-copy` returns PDF bytes. The body contains an `edit` object. Use zero-based page numbers. For example, `{"edit":{"kind":"highlight","page":0,"rect":[0.1,0.15,0.45,0.55],"text":"Review"}}` marks a displayed rectangle measured from the top-left. Crop and note use the same geometry. Rotate takes `page` and `degrees`. Arrange takes an ordered list of distinct `pages`; omitting a page extracts a subset. Merge takes `{"edit":{"kind":"merge"},"additional_document_id":"<second open document id>"}`. The source snapshots stay intact and the client receives a separate file.

Crop changes the CropBox. Cropped and unselected content must never be treated as securely erased. Rotation and annotations clone the primary document. Reordering imports the selected pages and their annotations and maps local bookmark destinations to the retained pages. Bookmarks exclusively targeting removed pages fall outside the selection. The primary document contributes output metadata. A merged secondary document contributes pages, annotations and local outlines. Catalogs with unsupported page-referencing features cannot be used for page selection or as a secondary import. Forms and signed inputs are read-only. Output is capped at 50 MiB and 100 pages.

## Checks on macOS ARM64

`python -m pytest -q tests/test_pdf_edit.py` passed eight cases with pypdf 6.21.4. Repeated the cases with `PYTHONPATH` pointing to an isolated pypdf 5.0.0 installation and all eight passed. `python -m pytest -q` passed 40 tests with the existing Starlette deprecation warning.

PDFium independently rendered note icons and highlights across all four page rotations, including nonzero crop origins and non-default user units. Tests compared the cropped raster to its source region pixel for pixel, verified retained page text/order and bookmark destinations after extraction/merge, and recovered the original note after reordering. The FastAPI test exercised the public route and reread the original upload. The native workflow was exercised separately in the following increment.

## Native editing and verification

A typed command applies an edit to an immutable per-tab snapshot. The worker writes a complete derived PDF before the host installs a revision. A stale revision, rejected input or failed write leaves the current tab intact. Undo/redo retains at most 12 inactive snapshots totalling up to 128 MiB per tab. The saved revision determines dirty state. Closing the tab removes its private history. The host protects both the primary and appended input paths and publishes the chosen copy through its atomic save routine.

The native editor offers region dragging and equivalent percentage inputs for keyboard users. It can append another open PDF and reorder or extract an explicit page sequence. A note appears at the chosen region's top-left corner. The browser organizer now shares the edit adapter and keeps its existing repeated-page and common-rotation contract. The adapter uses the already installed pypdf provider; no additional SDK or model weights are required.

- `python -m pytest -q tests/test_pdf_edit.py` passed nine tests on pypdf 6.21.4 and on the separately installed minimum 5.0.0. `python -m pytest -q` passed all 42 cases with one existing deprecation warning.
- `npm run build` in apps/desktop and `node --test apps/desktop/tests/*.test.mjs` from the root passed. All six Node tests passed.
- `cargo fmt --check`, `cargo test --locked --features custom-protocol`, and `cargo clippy --locked --all-features --all-targets -- -D warnings` in src-tauri passed. Five Rust tests include stale edit rejection, history eviction and branching, source preservation and safe publication.
- Rebuilt the frozen worker and the `custom-protocol,native-smoke` host. `python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --pdf-edits` exercised rotate, undo, redo, highlight, note, crop, page extraction and merge. It saved through the native host, reopened with PDFium and pypdf, verified source text, page order, bookmark targets, annotations and intact original bytes. Undo away from the saved revision marked the tab dirty and redo restored its saved state. The existing native PDF viewer and Markdown authoring smoke also passed.

The native automation provides the accepted destination at the save-panel boundary. UIA, VoiceOver, Windows native execution and real-world document qualification remain open. Rollback is a revert of the native and adapter increments followed by a rebuild.

The captured macOS window shows a note region over the rotated/cropped test document's second page. [PDF edit workspace](macos-pdf-edit.png)

The local Apple Silicon archive is `apps/desktop/build/Azeo-Document-Studio-0.6-dev-macOS-arm64.zip`, SHA-256 `15efe811d0668b8d32650d224ec359a2955c92865469700707e59e6bedd2f6bd`. Built with `npm run bundle -- --bundles app`, sealed the outer app ad hoc and re-extracted with `ditto`. `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py` both passed. The packaged worker check inspected, rendered, exported and produced a reordered PDF that reopened with the expected text.
