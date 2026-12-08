# 0.14 locale-aware Excel values and cell evidence

## Scope and acceptance

The 0.11 structured workbook reconstructs physical cells and records fragment sources. Values are literal text. Add explicitly selected US and German locale profiles that type unambiguous decimal, scientific and calendar values. Preserve the original string for every physical cell, its sheet address, units and source coordinates. Include a visible source-table image. Keep the existing string-only exports available.

Exercise decimal/group separators, signs, exponent notation, significant digits, signed zero, leading-zero IDs, dates, units, blanks, merged cells and formula-like strings. Reopen the XLSX, verify cell types, exact values and source mapping, and inspect worksheet XML for executable formulas. Use only existing dependencies. Apply bounds to cell maps and table crops and test the actual browser and native workflow. Rollback removes the additive profiles and rebuilds the previous worker.

## Typing policy and source records

Both profiles use an explicit source locale. Strict grouping rules distinguish decimal points and commas. Supported decimal, signed scientific, percent and unit-bearing values become Excel numeric cells only when their magnitude and precision can be represented under the 15-significant-digit policy. Positive signs and trailing fractional zeroes receive display formats. Identifiers with leading zeroes, negative zero, invalid dates, ambiguous strings, high precision and formula-like input retain literal text. ISO dates and the selected locale's date syntax are supported from 1 March 1900. The source interpretation cannot recover original spreadsheet formulas or verify the financial or scientific meaning of a number.

The Cell evidence sheet records each physical cell's original text, classification, unit, source table/page, target address, spans, bounds and review reason. The Table images sheet contains visible table crops. Unresolved grids preserve raw display strings and table-level bounds. The typed profile allows up to 20,000 evidence cells, 120 million rendered page pixels, 48 million crop pixels and 48 MiB of encoded crops. The existing string-only profiles retain their contracts.

## Executed checks

- `python -m pytest -q tests/test_excel_typed.py` passed 24 cases. Tests reopen the generated XLSX, compare dates, decimals, exponents, signs, units and literal strings, detect formula elements in worksheet XML, and compare stored crop pixels with a separately rendered source. The local API exercised the German profile with grouped decimals, units and dates.
- `python tests/qualify_excel.py <soffice> /tmp/azeo-tables-011-w3c` compared all 25 W3C source cells. All 16 native Excel numbers matched the Word source values. The other nine strings matched. LibreOffice Calc 26.8.3.1 then independently opened and resaved both synthetic workbooks. Each preserved numeric locale interpretation, literal formula-like content, 24 cell mappings and two source images. [W3C PDF6 source files](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF6.html)
- `.venv/bin/python -m pytest -q` passed 91 tests with ten optional-profile skips. With both optional profiles and OCR models, all 101 passed. Both runs reported the existing Starlette test-client deprecation warning. The TypeScript production build, Rust tests and all-features Clippy passed.
- `python tests/browser_markdown_smoke.py <port> --excel --word --equations --tables --layout --ocr` downloaded and reopened both typed workbooks in Chrome 158.0.8127.108. German and US parsing of the same signed numeric string produced the expected different numeric results.
- The first native smoke timed out across a host sleep interval. Both native locale runs then passed with `caffeinate -i python apps/desktop/tests/run_native.py <smoke-binary> --excel-us` and `--excel-de`, exercising cancellation, Save As, source preservation and output reopen. The temporary assertion lasted for each command.
- The extracted, ad-hoc sealed Apple Silicon archive `apps/desktop/build/Azeo-Document-Studio-0.14-dev-macOS-arm64.zip` has SHA-256 `ceb466020c0b4deeaae9afadd8e65866ab826b9869448730f26c358178516cf2`. `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py <worker> --layout --ocr --tables --equations --word --excel` passed. Native Windows qualification remains pending.
