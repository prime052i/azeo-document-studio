# 0.10 offline OCR and searchable PDF

## Scope and acceptance

The viewer and Markdown exporter currently read native PDF characters. A scan with no text layer cannot be searched. Provide explicit local language selection, selective OCR for scanned and mixed pages, and a searchable copy that preserves page appearance, geometry and existing words. Exercise English, French and German labeled images with visible accents and numeric signs, record character and word error rates, reopen with independent readers and compare pixels. Test repeated processing, missing models, forms, bounds and cancellation through the native worker. Keep PDFs and models local at runtime. The optional binding and pinned language files require separate dependency and license evidence. Rollback rebuilds the previous worker and leaves user originals intact.

## Implementation and limitations

The optional worker profile uses Tesseract 5.5.4 through tesserocr 2.13.0 and Leptonica 1.87.0 on macOS ARM64. Three tessdata_fast files come from the 4.1.0 tag at commit `65727574dfcd264acbb0c3e07860e4e9e9b22185`. The model repository publishes the Apache 2.0 license and the Python binding publishes the MIT license. The frozen profile carries the model license and the binding's distribution metadata. The tested CPython 3.13 Apple Silicon wheel requires macOS 15 or newer and has SHA-256 `99ab3cca8197b15a5bea31bd1bcabf60577f7ec5252c20b0a7eb7ffbcd72a1c3`. A distribution review of the bundled native image libraries and their notices remains open. [Binding distribution](https://pypi.org/project/tesserocr/2.13.0/) · [Pinned models and license](https://github.com/tesseract-ocr/tessdata_fast/tree/65727574dfcd264acbb0c3e07860e4e9e9b22185)

Each processed PDF has limits of 100 pages, 50 MiB input/output, 12 million raster pixels per page, 120 million processed pixels per document, 500,000 existing glyphs, 1,000 image placements per page and 50,000 newly recognized words. The native host applies its existing cancellation, timeout and worker resource limits. Browser processing uses the existing trusted-document development server. Forms, signatures and encrypted PDFs follow the existing edit restrictions. A run with zero new words preserves the input bytes. Generated invisible Forms store their input hash and per-word evidence and retain original page graphics, annotations and outlines. The evidence is document content and must be included in future redaction handling.

## Labeled recognition

`AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models python tests/qualify_ocr.py` processed nine independently specified reference strings twice. The first profile used clean raster text. The second downsampled each image to 480 × 67 and rotated it 1.5 degrees before PDF embedding. Error counts use Levenshtein distance over Unicode code points including spaces, or over whitespace-delimited words.

| Language | Distinct strings | Reference characters / words | Clean CER / WER | Downsampled and rotated CER / WER |
|---|---:|---:|---:|---:|
| English | 3 | 63 / 11 | 0/63 · 0/11 | 0/63 · 0/11 |
| French | 3 | 73 / 12 | 0/73 · 0/12 | 0/73 · 0/12 |
| German | 3 | 52 / 10 | 0/52 · 0/10 | 0/52 · 0/10 |

These fixtures cover accents, minus signs, decimal amounts and short printed phrases in one font. Production accuracy, handwriting, complex page layouts, broad field scans and other language models remain unqualified.

## Executed checks

- `python -m pytest -q tests/test_ocr.py` passed eight integration and regression cases with both the default pypdf and minimum pypdf 5.0.0. PDFium independently extracted individual words at their expected coordinates. Tests compared page pixels, checked repeated OCR and a preexisting third-party invisible word, retained an outline and link, tested crop/rotation/user unit, rejected over-budget pages and reopened a local endpoint response.
- `.venv/bin/python -m pytest -q` passed 54 tests with ten optional-profile skips. With both optional extras and provisioned models, all 64 passed. Both runs emitted the existing Starlette test-client deprecation warning.
- `npm --prefix apps/desktop run build` passed. `node --test apps/desktop/tests/*.test.mjs` passed six tests. `cargo test --locked --manifest-path apps/desktop/src-tauri/Cargo.toml --features custom-protocol` passed ten tests. `cargo clippy --locked --manifest-path apps/desktop/src-tauri/Cargo.toml --all-targets --all-features -- -D warnings` passed.
- `python tests/browser_markdown_smoke.py <port> --layout --ocr` passed in Chrome 158.0.8127.108, including the French searchable PDF download and reopened content.
- `python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --ocr` passed with a frozen worker in the real macOS shell. The exercise selected French, cancelled a job, applied OCR, found one accented result, repeated recognition and saved the edited copy. The harness reopened the result and compared pixels and original bytes.
- `npm --prefix apps/desktop run bundle -- --bundles app` produced the local Apple Silicon development archive `apps/desktop/build/Azeo-Document-Studio-0.10-dev-macOS-arm64.zip`, SHA-256 `a4012e53fb523505b27838e8a0c38e9ac59ffdf128c42d84cab8ae20b5ef1727`. Ad-hoc signing, archive extraction, `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py <extracted-worker> --layout --ocr` passed. The extracted worker recognized all three labels offline. Native Windows qualification remains pending.
