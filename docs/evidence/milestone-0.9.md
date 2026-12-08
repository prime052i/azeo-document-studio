# 0.9 figures, captions and attachments

## Scope and acceptance

The native package currently saves full-page images and an image-object count. It cannot identify reusable figure regions or list file attachments. Add a catalog of visible raster placements, caption-associated vector regions and attachment metadata. Package safe PNG region renderings with source bounds, hashes, caption line references and a readable Markdown index. Preserve page images and the original file as evidence for unresolved regions. Keep external names out of archive paths. Verify recall and bounds against author-defined regions and compare the saved crops pixel-for-pixel with the independently rendered PDF. Exercise rotated pages, table exclusions, duplicate attachment names, metadata-only handling, resource limits and both export entry points. No new runtime dependencies.

## Behavior and bounds

The native extractor collects visible image placements and groups touching or closely spaced vector paths around numbered captions. It excludes detected table rulings and page-sized rectangle backgrounds. The gallery renders the page once, crops by integer pixel bounds, records canonical coordinates, hashes the PNG and links to the caption's mapped line. The gallery can reuse a full-page image. It preserves eligible native DeviceRGB/DeviceGray JPEG bytes under a content-derived name after validating dimensions, image mode and decode. Alpha masks, decode transforms and other image encodings use the rendered region. No dependency or model was added.

Attachment handling visits the embedded-file name tree, catalog/page associated files and file-attachment annotations. The catalog groups repeated references to one file specification and distinguishes independent specifications with the same filename. It reads bounded metadata and leaves payloads in the source PDF. Malformed structures produce an explicit catalog warning. The development browser and native worker both use the ordinary Markdown export path.

Each page is limited to 64 raster placements, 64 candidate captions and 512 drawing paths. The package emits up to 512 figure entries and 48 million additional crop pixels. Native JPEG preservation has a separate 16 MiB encoded budget and 48 million decoded pixels per document. The attachment walker caps references, metadata strings, name-tree nodes and unique file specifications. If adding supplemental assets would exceed the original package budget, export retries with the original document, page and source-map evidence and records an omission warning.

## Labeled comparisons

The fixture author specified two positive regions from drawing coordinates and a separate ruled table. Export recovered both regions, matched both captions and excluded the table. Intersection over union was 1.0000 for the raster placement and 0.9825 for the chart including its half-point stroke margin. Both saved PNGs matched the corresponding pixels of a separately rendered PDFium page exactly. These figures describe this synthetic fixture. Multi-panel diagrams, uncaptioned vector-only figures, unusual caption languages or displaced captions require wider qualification.

Additional cases exercise a rotated page, transparent raster masks and vector overlays, two placements of the same original JPEG, duplicate attachment names, a name with path separators, repeated associations and a malformed name tree. The test prevents attachment payload decoding while enumerating associated entries. The package-budget and crop-budget regressions reopen the result and check the original source and page images.

Rollback is a revert of this increment followed by rebuilding the adapter. The added catalog has its own version. Existing source and layout maps retain their coordinates and Unicode ranges.

## Executed checks on Apple Silicon

- `python -m pytest -q tests/test_figures.py` passed nine cases. Repeated with `PYTHONPATH=/tmp/azeo-09-pypdf5` and pypdf 5.0.0, the supported minimum. All nine passed. The tests compare the catalog with its schema and exercise the actual local export endpoint.
- `.venv/bin/python -m pytest -q` passed 53 tests and skipped three optional Docling tests. The environment with `.[dev,layout]` passed all 56. Both reported the existing Starlette deprecation warning. `node --test apps/desktop/tests/*.test.mjs` passed six tests.
- Built the adapter with `python apps/desktop/engine/build.py --layout` and the shell with `cargo build --locked --manifest-path apps/desktop/src-tauri/Cargo.toml --features custom-protocol,native-smoke`. `python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --figures` passed a real native Markdown export. Reopening the package confirmed both PNG regions, the source PDF, the Markdown gallery link and attachment metadata. The separate `--layout` run also passed.
- Built the development bundle with `npm --prefix apps/desktop run bundle -- --bundles app`. The local Apple Silicon archive is `apps/desktop/build/Azeo-Document-Studio-0.9-dev-macOS-arm64.zip`, SHA-256 `3ee45266c585d2da3caeeba880ebbd175809f6fe930722b6085eaae8132c589a`. After ad-hoc outer signing and extraction, `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py <extracted-worker> --layout` passed. Native Windows qualification remains pending.
