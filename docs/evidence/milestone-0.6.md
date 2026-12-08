# PDF annotations and page organization

## Scope and acceptance

At be97f64 the browser can emit selected and rotated pages, and the native shell views immutable PDFs. Add a local page organizer and standard PDF annotations with undo, a rendered preview and atomic Save As. Work from private snapshots. Preserve visible page content and existing document structures within the supported subset. Reject a requested transformation when it would discard an unhandled form, signature, navigation or metadata structure. Never describe cropping or an annotation as permanent redaction.

Use synthetic fixtures for rotation, crop, reordered and extracted pages, multiple input documents, existing bookmarks and annotations. Reopen output in independent PDFium, compare visible positions and text, and inspect standard annotation dictionaries with pypdf. Verify original bytes on success, invalid operations, cancellation and undo. Keep the Windows gate pending. No new licensed PDF SDK is required for this increment. A revert and rebuild restores the prior viewer and leaves source PDFs intact.

## Local adapter and API

Authenticated `POST /api/documents/{id}/edited-copy` returns PDF bytes. The body contains an `edit` object. Use zero-based page numbers. For example, `{"edit":{"kind":"highlight","page":0,"rect":[0.1,0.15,0.45,0.55],"text":"Review"}}` marks a displayed rectangle measured from the top-left. Crop and note use the same geometry. Rotate takes `page` and `degrees`. Arrange takes an ordered list of distinct `pages`; omitting a page extracts a subset. Merge takes `{"edit":{"kind":"merge"},"additional_document_id":"<second open document id>"}`. The source snapshots stay intact and the client receives a separate file.

Crop changes the CropBox. Cropped and unselected content must never be treated as securely erased. Rotation and annotations clone the primary document. Reordering imports the selected pages and their annotations and maps local bookmark destinations to the retained pages. Bookmarks exclusively targeting removed pages fall outside the selection. The primary document contributes output metadata. A merged secondary document contributes pages, annotations and local outlines. Catalogs with unsupported page-referencing features cannot be used for page selection or as a secondary import. Forms and signed inputs are read-only. Output is capped at 50 MiB and 100 pages.

## Checks on macOS ARM64

`python -m pytest -q tests/test_pdf_edit.py` passed eight cases with pypdf 6.21.4. Repeated the cases with `PYTHONPATH` pointing to an isolated pypdf 5.0.0 installation and all eight passed. `python -m pytest -q` passed 40 tests with the existing Starlette deprecation warning.

PDFium independently rendered note icons and highlights across all four page rotations, including nonzero crop origins and non-default user units. Tests compared the cropped raster to its source region pixel for pixel, verified retained page text/order and bookmark destinations after extraction/merge, and recovered the original note after reordering. The FastAPI test exercised the public route and reread the original upload. Native edit preview, session undo/redo and the edited-PDF Save As panel are the next part of 0.6. These API checks do not qualify the complete milestone.
