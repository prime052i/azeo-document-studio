# Document work area

The previous Mac layout opened the command strip and desktop thumbnail dock with the document. Opening a file put keyboard focus on its tab. This change should give the page more space on open, put the keyboard in the document and let the user expand the work area without losing their page, zoom, draft or inspector inputs. Check actual canvas dimensions in the native webview, exercise the menus and verify Focus view on a PDF and a Markdown draft. The preceding task-menu archive provides local rollback.

## Mac measurements

The native webview reported the following CSS pixel dimensions on the same 1,120-pixel-wide window. Folding the Home command strip recovered 63 pixels vertically. With both PDF side panels open, entering Focus view increased the canvas width from 676 to 1,120 pixels. The measurement covers the scrollable document canvas. The illustrated page uses Fit page zoom.

| Layout | Canvas height |
|---|---:|
| Home commands expanded | 514 px |
| Commands folded | 577 px |
| Focus view | 621 px |

![PDF page in Focus view on macOS](macos-focus-view.png)

## Verification

| Command | Result |
|---|---|
| `npm --prefix apps/desktop run build` and `node --test apps/desktop/tests/*.test.mjs` | TypeScript and Vite build passed, 8 frontend tests passed |
| `.venv/bin/python -m pytest -q` | 140 passed, 14 optional tests skipped |
| `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models /tmp/azeo-layout-08-env/bin/python -m pytest -q` | 154 passed |
| `cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol` | 11 host tests passed |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --focus-view --capture docs/evidence/macos-focus-view.png` | Real Mac menu and button toggles, keyboard page navigation, pending note, Markdown draft, per-tab mode, escape and panel restoration passed |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` | General desktop smoke passed, including responsive layout, selection, Markdown edits and saving |
| Same native smoke command with `--menus` and with `--large-pdf` | Native menus and the 5,000-page reading-mode check passed |

The fixture contains generated pages and synthetic text. No dependency or stored document format changed. Tests ran on macOS ARM64. Native Windows and screen-reader interaction remain unverified.

The macOS development archive SHA-256 is `51d657f2115bfbd5cbda752258046f1e9772426a6d94a1b5086f9cad101717ef`. Its worker rendered the first, middle and final pages of generated 1,020- and 5,000-page PDFs. After installation the app passed `codesign --verify --deep --strict` and its executable matched the built bundle.
