# 0.17 Print layout and publishing

## Scope and acceptance

The current browser prints a Markdown preview and creates a basic text-only PDF. Add a bounded print composer with Letter/A4 paper, explicit source-page ranges, single-page, two-up and booklet layouts, plus typeset Markdown. Preserve originals. Render selected PDF pages into passive print sheets, and declare the sampling and text-selection tradeoffs. Use the same sheet PDF for preview, Save As and the macOS system print operation. Booklets pad to a multiple of four and label the duplex edge needed. Keep physical printing behind the user's system dialog.

Test ordering, blank padding, geometry, visible colors and text, deterministic output and invalid ranges. Exercise the browser controls and macOS print path. Examine the available printer destinations and record which hardware behaviors can be measured. Reuse PDFium, ReportLab and its licensed Vera fonts. Rollback removes the additional print commands and rebuilds the previous worker.

## Rendering and coverage

Single-page output is portrait. Two-up and booklet output are landscape. Booklets pair the outermost with the innermost selected page, padding the signature with blank slots. A quarter-inch inset surrounds each slot. Page numbers are one-based and may be explicitly reordered. A repeated or out-of-range page is refused.

Source PDFs are sampled with PDFium at two pixels per PDF point and placed as images, including visible page annotations. Interactive form appearances are refused. Output resolution depends on source scale and the chosen sheet. Typeset Markdown retains selectable vector text and embedded Vera regular/bold in headings, paragraphs, lists and tables. External images and links use the passive text representation from 0.16. The typesetter refuses unavailable glyphs and oversized tables. This report template has a limited script repertoire and inline styling. Print copies have a 140-million-pixel source budget, a 64 MiB encoded-image budget and a 96 MiB output cap. The macOS host draws only these worker-generated sheets.

## Executed checks

- `python -m pytest -q tests/test_print.py` passed twelve cases. They verified order, page dimensions, blanks, slot center colors, deterministic PDF input output, source forms of page ranges, refusal of invalid selections, embedded fonts, selectable Markdown and the authenticated API.
- `xcrun clang -fobjc-arc -framework AppKit -framework PDFKit apps/desktop/tests/print_macos_check.m -o /tmp/azeo-017-mac-print-check` built a file-only QA host. `python tests/qualify_print.py /tmp/azeo-017-mac-print-check` observed and cancelled the genuine system panel, then compared macOS print-to-file results with the generated sheets. The first run exposed an approximately 11-point shift with PDFKit's default print placement. The final AppKit view draws each already-imposed PDF page at the sheet origin. Four A4 portrait sides and two Letter booklet sides each measured 0.0000/255 mean absolute RGB error over the common raster extent at 72 dpi. The A4 system paper dimensions rounded to whole points. No target was relaxed.
- `.venv/bin/python -m pytest -q` passed 112 tests with ten optional skips. The OCR/layout environment passed all 122. Both emitted the existing Starlette test-client warning. The TypeScript production build, six Node tests, ten Rust tests and Clippy with all targets/features passed.
- `python tests/browser_markdown_smoke.py <port> --print --office --slides` opened the prepared booklet in Chrome's PDF preview, downloaded the same two-sheet PDF and verified that changing to an invalid range removed the stale preview. `caffeinate -i python apps/desktop/tests/run_native.py <smoke-binary> --print` exercised native booklet setup, Save As, paper dimensions and original-file retention.
- The Objective-C bridge uses the macOS SDK and the existing locked cc build crate. The worker includes the two ReportLab-distributed Vera font files and their Bitstream license. `lpstat -p -d` reported no destinations and no default printer. Physical duplex direction, trays, printer margins, driver behavior and Windows print remain pending.
- The extracted macOS ARM64 development archive passed `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py <worker> --layout --ocr --tables --equations --word --excel --slides --office --print`, including a typeset booklet produced by the frozen worker. Archive `apps/desktop/build/Azeo-Document-Studio-0.17-dev-macOS-arm64.zip` has SHA-256 `971b2181101209a4a2484623298728646b900b2bc17e524e2fbdca8ebc38ef8f`.

## Mac toolbar build recheck, December 8, 2026

The installed Mac build from `27d739b` opened a generated five-page color PDF. **File → Print… → Save print PDF…** and the native Save dialog wrote five US Letter pages. PDFium rendered all five independently and their center colors matched the original order. The source bytes were unchanged. The printed pages consist of images and have no selectable source text. Opening a Markdown file and using the same print command produced a one-page PDF with selectable headings, accented text and a decimal table value.

The native runner passed with `--print`. Running `.venv/bin/python tests/qualify_print.py /tmp/azeo-017-mac-print-check` also exercised AppKit file output. The A4 single-page and Letter booklet cases each had a maximum mean RGB error of 0.0000/255 against the prepared sheets at 72 dpi. The system print dialog cancellation check also passed.
