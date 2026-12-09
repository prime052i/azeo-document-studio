# Mac document title and PDF commands

The Mac window previously showed the app name in the native title bar and again in a branded row with a single document tab. The acceptance check is to show the active filename in the native title, reserve the tab row for switching between documents, and keep the PDF toolbar, document focus and native commands available. No data migration or new dependency is needed. The previous toolbar build is the local rollback bundle.

![Installed Mac window with the filename above the PDF toolbar and three sample pages in the sidebar](mac-single-document.png)

## Installed Mac checks

The macOS ARM64 development bundle was installed in Applications. Opening a generated three-page PDF through Finder's open-file path set the window title to `Compression sample.pdf`. The accessibility tree exposed the document and PDF toolbar. The single-document screenshot shows the page directly beneath the toolbar. Applying an edit appended “ — Edited” to the native title, and saving the copy cleared that marker.

| Command exercised through the installed app | Output verified |
| --- | --- |
| File → Print… → Save print PDF… | The native Save dialog wrote a three-page print PDF. Each page reopened and rendered on a US Letter sheet. The print composer rasterizes PDF inputs. [System print panel and print-to-file checks](milestone-0.17.md) |
| File → Export → Markdown Package… | The ZIP contained the three measurement headings in document.md, a three-page source map, a JPEG asset and a byte-identical source PDF. [Markdown to HTML and EPUB checks](milestone-0.16.md) |
| Tools → Stamps, Watermark and Compression… → Lossless compression → Apply review operation → Save edited PDF as… | The file shrank from 25,981 to 17,056 bytes (34.4%). On all three pages, extracted text, page dimensions and encoded image bytes matched. PDFium rendered identical pixels at 72 and 144 dpi. The original SHA-256 was unchanged. |

Lossless compression applies to page content streams and retains the source bytes when rewriting does not save space. The native viewer accepts up to 5,000 pages and 2 GiB. Printing, conversion and editing, including compression, have a 100-page, 50 MiB processing limit. [Large PDF checks](large-pdf-viewer.md)

## Regression and packaging checks

- `.venv/bin/python -m pytest -q tests/test_pdf_forms_review.py tests/test_document_model.py tests/test_print.py` passed 29 tests. The full `.venv/bin/python -m pytest -q` passed 140 with 14 optional skips.
- `npm --prefix apps/desktop run build` passed. All nine JavaScript tests and all 11 Rust tests passed.
- `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` passed in separate runs with no flag, `--menus`, `--focus-view`, `--figures` and `--print`. Closing the second tab increased the PDF canvas height and returned keyboard focus to the remaining page. Zoom-in followed immediately by zoom-out restored the initial page width.
- The packaged worker reopened edited copies, exported mapped Markdown and rendered first, middle and last pages of 1,020- and 5,000-page documents. It rejected 5,001 pages. The installed executable matched the packaged executable and passed `codesign --verify --deep --strict` on its app bundle. The local development archive SHA-256 was `b406bd5234863d339ae5996324bb30524d47f2ad5ac035cd2fdd2892d87defda`.
- Windows native qualification and physical printer output remain pending.
