# Milestone 0.2 verification

December 7, 2026. macOS 27.2.1 ARM64, Python 3.13.18, local branch `master` before its first commit. Package version remains 0.1.0. All inputs were synthetic. No files were published.

| Check | Command | Result |
|---|---|---|
| Before implementation | `.venv/bin/python -m pytest -q` | 11 passed |
| Native model, geometry, compatibility and error paths | `.venv/bin/python -m pytest -q tests/test_document_model.py` | 12 passed |
| Full suite in the activated project venv | `python -m pytest -q` | 23 passed |
| Minimum dependency in a separate venv | `python -m pip install -e '.[dev]' 'pdfplumber==0.11.9'`, then `python -m pytest -q tests/test_document_model.py` and `python -m pytest -q` | 12 targeted and 23 total passed |
| Dependency resolution | `python -m pip check` | No broken requirements in either environment |
| Browser smoke | `python tests/browser_markdown_smoke.py 54972` in an isolated Playwright 1.65.3 environment against local uvicorn | Chrome 158.0.8127.108 passed open, render, extract, table preview, ZIP download, source/model verification and close |

For the browser check, start the local application and run the smoke script with its port. The script defaults to 8765. It uses installed Chrome and keeps downloads in a temporary directory. The pytest runs reported one Starlette deprecation warning about the httpx TestClient transport.

## Coverage and limitations

- Unit and integration checks use independent PDF coordinates, raster landmarks and text bounds at 0°, 90°, 180° and 270°, translated media/crop origins and two PDF unit scales. A crop extending beyond the media box and a page with only an embedded image exercise the visual fallback.
- The frozen 0.1-format ZIP contains a synthetic three-page ReportLab/pypdf document, its baseline page JSON, Markdown, page PNGs and manifest. The fixture SHA-256 is `66ad2151d37f8a34c760196d1af6798631fea901e804b6c7a6f471bc25000281`. Re-export through the existing HTTP API preserves its source bytes and legacy page data. The exported model passes its Draft 2020-12 JSON Schema. The checks cover duplicate Unicode text at distinct offsets, raw table values, image hashes and dimensions, and deterministic model serialization for the same input and engine versions.
- Input limits include 50 MiB, 100 pages, 500,000 native glyphs and 100,000 expanded table cells per document. PNG rendering checks rounded dimensions against the 12-million-pixel limit. The ZIP writer enforces 128 MiB of uncompressed member data. Parsers still allocate memory in-process before some limits can be applied.
- The tests ran with pdfplumber 0.11.10 / pdfminer.six 20260107 and pdfplumber 0.11.9 / pdfminer.six 20251230. The project environment also used pypdf 6.21.4, pypdfium2 5.15.2 and Pillow 12.3.0. The pdfplumber wheel SHA-256 values were `7741ea81bf165b474b153e6789d10d18e06b6ddcf3ec84289c3ef2fed6802580` for 0.11.10 and `33ec5580959ba524e9100138746e090879504c42955df1b8a997604dd326c443` for 0.11.9. The development-only validator jsonschema 4.26.0 and its installed attrs, referencing, jsonschema-specifications and rpds-py dependencies declare MIT licenses. Platform release locks and a full dependency audit remain release gates.
- This run covers the local Mac browser and Python application. Windows, native desktop packaging, assistive technology, large-document performance and corpus-level extraction accuracy require separate qualification.
