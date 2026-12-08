# Desktop task menus

The installed desktop shell exposes six document commands in its native menus. The workspace toolbar provides additional actions, but page editing, review, security and individual export formats lack menu entries. Add a shared catalog for the native menu bar and an in-window task ribbon. Check command dispatch, page and tab boundaries, optional engine capabilities, modal dialogs and reading mode against the existing controls. Exercise the menus in a native Mac build and keep the preceding workspace archive for rollback.

The menu catalog now contains 49 application commands across File, Edit, View, Page Layout, Convert, Review, Forms, Protect, Window and Help. Home displays the existing toolbar. The Mac application and Window menus also provide system actions. Right-click or Shift+F10 opens a context menu on a document tab or page thumbnail. Native application commands and ribbon actions use the same availability checks and handlers.

![Mac Review ribbon with document tabs, thumbnail sidebar and page inspector](macos-task-menus.png)

## Verification on macOS ARM64

| Command | Result |
|---|---|
| `node --test apps/desktop/tests/menu.test.mjs` | 2 passed, including catalog coverage and command availability |
| `npm --prefix apps/desktop run build` and `node --test apps/desktop/tests/*.test.mjs` | TypeScript and Vite built, 8 frontend tests passed |
| `.venv/bin/python -m pytest -q` | 140 passed, 14 optional tests skipped |
| `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models /tmp/azeo-layout-08-env/bin/python -m pytest -q` | 154 passed |
| `cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol` | 11 host tests passed |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --menus --capture docs/evidence/macos-task-menus.png` | Selected native AppKit commands for last page, password protection and editable Word. Reopened the Word output. Exercised modal disabling, both context menus, keyboard focus restoration, the note inspector, Markdown split view and offline help. |

Build the native test executable with `cargo build --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol,native-smoke`. The test-only AppKit menu driver uses the existing optional bindings. This change introduces no production dependency or data migration. Native Windows and screen-reader interaction remain unverified. The previous Mac development archive is `Azeo-Document-Studio-0.26-workspace-dev-macOS-arm64.zip`.

The default native smoke and `--large-pdf` runs also passed, including disabled processing commands in reading mode and Find on page 5,000. The development archive SHA-256 is `6cb2d0cc7af3a9683f153b81a4ae320d7626195e8fdcdd644b4fbde0a54883af`. The unpacked worker passed the packaged large-PDF checks. The installed Mac bundle passed `codesign --verify --deep --strict` and its executable matched the built bundle.
