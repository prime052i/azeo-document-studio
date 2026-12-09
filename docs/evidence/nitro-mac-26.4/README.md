# Mac menu reference

The reference is the installed Nitro PDF Pro 26.4 for macOS with a generated three-page PDF in front. [Native menu bar](menu-strip.png) · [Document window](document.png) · [In-window toolbar comparison](toolbar/README.md)

Azeo previously placed navigation in View and exposed separate Convert, Review, Forms and Protect menus. The acceptance check for this change is to locate every existing Mac command exactly once, open a PDF using the native shortcut, navigate it through Go, open a tool and export a Word copy through the native menu. The document canvas retains its space. Azeo uses its own icons, wording for operations with different behavior and existing command handlers. The change adds no dependency or document migration. Reverting the menu change restores the previous layout.

## Reference coverage

The [live menu gallery](live-menus.md) covers all ten top-level application menus and the 30 submenus exposed with the sample PDF open. Each screenshot is paired with the enabled and dimmed command names. Private account, device and document rows are masked. The [installed command inventory](inventory.md) also covers menu variants from the bundled English definition.

The [action gallery](actions.md) records 44 native menu selections on a disposable copy, including page navigation, the Go to Page dialog, search, zoom, sidebar panels, tool selection, grid and split view. Tool captures show the state immediately after selection. Actions that send documents, change accounts or run external services were left at their menu entries.

## Azeo command paths

| Task | Location in the Mac build | Behavior |
|---|---|---|
| Open, save and print | File | Open a local document, save a copy or configure a print job. |
| Convert and publish | File → Export | Pick one of eight output profiles. Availability follows document type and installed adapters. |
| Search or recognize text | Edit → Find or OCR | Search the current PDF page or open the OCR inspector. |
| Zoom or show navigation | View | Fit the page or its width, show thumbnails or open the table of contents. |
| Navigate | Go | First, previous, next, last or a numbered page. Commands disable at page boundaries. |
| Annotate and fill forms | Tools | Open the note, highlight or form inspector. |
| Redact regions | Format | Preview regions and save a redacted copy. |
| Reorder or extract pages | Arrange | Set the page sequence. Nitro's object stacking, grid and locking commands remain gaps. |
| Work with Markdown | View → Markdown Editor | Switch among source, split and visual editing. |
| Manage tabs or get help | Window and Help | Switch open tabs or open the offline guide. |

Azeo implements 51 shared application commands on macOS. The native test resolved every command by its actual AppKit menu path, including disabled entries. It performed the note, page navigation, protection, Word export, Markdown view, help and close actions. Nitro also offers tools such as measurement, freehand drawing and form-field creation. Those operations have no corresponding Azeo menu action in this build.

[Installed Azeo showing the same sample PDF](azeo-document.png)

## Verification on macOS ARM64

| Command | Result |
|---|---|
| `npm --prefix apps/desktop run build` and `node --test apps/desktop/tests/*.test.mjs` | Build succeeded and 9 tests passed. |
| `cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol` | 11 tests passed. |
| `.venv/bin/python -m pytest -q` | 140 passed, 14 optional tests skipped. |
| `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models /tmp/azeo-layout-08-env/bin/python -m pytest -q` | 154 passed. |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --menus` | All Mac command paths resolved. Native actions and Word output passed. |
| Same runner with default arguments, `--focus-view` and `--large-pdf` | Editor, canvas restoration and 5,000-page navigation passed. |
| `codesign --verify --deep --strict '/Applications/Azeo Document Studio.app'` | Installed local development bundle verified. Its executable matched the packaged build byte for byte. |

The local development archive SHA-256 is `3b91806d627d65d5b1af206dbe082cdd65acf2a3ad2b120e7272af103059b2c7`. The previous Mac menu build is the rollback archive. Native Windows qualification remains pending.
