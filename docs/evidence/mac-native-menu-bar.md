# macOS native menu bar

The Mac welcome screen and open documents displayed a second Home–Help row below the header. Remove that category row on macOS, keep native menu commands and allow optional access to the document toolbar and its export settings. Check the welcome screen, native actions, Focus view and large-document handling. The preceding Focus view archive provides local rollback.

![Mac welcome window with the native menu bar outside the document window](macos-native-menu-welcome.png)

On the same 1,120-pixel-wide Mac test window, the default PDF canvas height increased from 577 to 610 CSS pixels. Native menu actions opened the note inspector and protection dialog, exported a Word document and switched the Markdown editor view. The welcome window and open document both passed the check for absence of in-window command categories.

| Verification command | Result |
|---|---|
| `npm --prefix apps/desktop run build` and `node --test apps/desktop/tests/*.test.mjs` | Build succeeded, 8 frontend tests passed |
| `cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol` | 11 passed |
| `.venv/bin/python -m pytest -q` | 140 passed, 14 optional tests skipped |
| `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models /tmp/azeo-layout-08-env/bin/python -m pytest -q` | 154 passed |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --menus --capture docs/evidence/macos-native-menu-welcome.png` | Native menus, optional toolbar, context menus, Word output, Markdown views, offline help and welcome screen passed |
| Same native runner with default arguments, `--focus-view` and `--large-pdf` | General desktop, layout restoration and 5,000-page checks passed |

The local development archive SHA-256 is `9b65493a286a7581ea938e4e380cad3ea8a5611ea0003a99623fb2c4f084b75f`. The installed executable matched the built bundle and passed macOS code-signature verification. Native Windows execution remains pending.
