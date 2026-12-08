# Native PDF viewer

## Scope and acceptance

At d4728ba the desktop requested a full-page PNG on every visit. The page list contained numbers, and the raster carried no selectable text. This increment uses the existing PDFium adapter for glyph geometry, page images, local outline destinations and viewport tiles. The document stays in its private tab snapshot. No dependency or source-format change is required.

Exercise the cropped, rotated, accented and image-only fixture. Check search locations against native glyphs and rendered pixels, confirm tile placement at page edges, navigate with the keyboard, and measure navigation on a generated 100-page document. Run the packaged adapter in the native webview. Rollback consists of reverting the viewer increment and rebuilding the shell and adapter together.

## Behavior and limits

PDFium supplies glyph order, Unicode characters and ink bounds. The layer uses the same crop and rotation as the raster, omits out-of-crop glyphs and keeps generated spaces for copy and search. Scanned pages without native text have an empty layer. Search is literal and case-insensitive, with a 256-character query and a displayed limit of 1,000 matches. Local outline destinations navigate directly. External actions are inert. Vertical writing, complex scripts and assistive technology still need independent qualification.

The navigation dock loads visible thumbnails up to 128 pixels on the longest edge. The page preview is bounded at 1,440 pixels. At 200% the adapter rasterizes visible 768-pixel tiles directly, including partial edge tiles. The workspace caches up to 96 responses within 24 MiB, drops stale queued requests and evicts by last use. The document limit remains 100 pages and 50 MiB. Text has a 50,000-glyph page limit and 500,000-glyph search budget. Each viewed PDF uses one lazy reader process, with at most eight open tabs. Source snapshots and saved file formats are unchanged.

## Verification on macOS ARM64

Apple M6, macOS 27.2.1, development host and frozen local adapter. Commands below use the project Python environment. Native commands used the 0.3 Xcode and Cargo target paths.

| Check | Command | Result |
|---|---|---|
| Adapter and geometry | `python -m pytest -q tests/test_pdf_viewer.py tests/test_desktop_engine.py` | 9 passed. Four rotations checked against dark ink within one bitmap pixel. Six tiles stitched against a full independent render invocation. Glyphs at the page crop, accented text, generated whitespace, blanks and local/external outline destinations covered. |
| Compatible provider | Same viewer tests with `PYTHONPATH` pointing to an isolated pypdfium2 4.30.0 install | All 6 passed. The main suite ran with 5.15.2. |
| Full Python suite | `python -m pytest -q` | 32 passed, one existing Starlette deprecation warning. |
| Frontend | `npm --prefix apps/desktop run build` and `node --test apps/desktop/tests/viewer-data.test.mjs` | TypeScript and embedded Vite build passed. Both tests passed, including cache eviction, request priority, cancellation and literal search ranges. |
| Rust | `cargo fmt --check`, `cargo test --locked --features custom-protocol`, `cargo clippy --locked --all-targets --all-features -- -D warnings` in src-tauri | Formatting and lint passed. Three tests passed, including size and truncation checks before allocating response frames. |
| Native | `python apps/desktop/engine/build.py` in the desktop build environment, `cargo build --locked --features custom-protocol,native-smoke` in src-tauri, then `python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` | Native WebKit exercised a cropped and rotated PDF, outline jump, thumbnail, WebKit text selection and plain-text copy event, two matching phrases, highlight rectangles, viewport tile and existing tab, dialog and export flows. |

## Navigation benchmark

Run `/usr/bin/time -l python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --benchmark`. The harness generates a 100-page, 46,834-byte native-text PDF, scrolls the thumbnail dock to ten nonadjacent pages, opens each, then repeats. Timing starts at navigation and ends when the PNG has loaded and the expected page text is present. It samples at 50 ms. The first PDF and initial reader startup are outside the page samples.

| Implementation | First visits p50 / p95 | Repeat visits p50 / p95 | Harness wall time | Maximum RSS reported by time |
|---|---|---|---|---|
| Initial viewer with one frozen process per request | 5,695 / 5,980 ms | 53 / 56 ms | 62.23 s | 118,226,944 bytes |
| Reusable PDF reader with the same cache | 52 / 53 ms | 52 / 53 ms | 4.99 s | 117,456,896 bytes |

The percentiles use the median and nearest-rank p95 across ten samples per traversal. These times include the sampling interval. The RSS column is the harness command's high-water measurement. Combined memory across WebKit, app and renderer processes was not measured. Cold PDF open, image-heavy technical documents, physical high DPI and sustained continuous scrolling need separate measurements. Windows remains pending by user direction.
