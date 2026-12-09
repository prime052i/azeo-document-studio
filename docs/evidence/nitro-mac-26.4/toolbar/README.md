# In-window PDF toolbar on macOS

The earlier comparison covered the system menu bar. With a PDF open, Nitro also has a compact row of labeled controls for navigation, zoom, markup, forms, review and search. Azeo previously put several of these commands in the system menus or an optional, separate toolbar.

For this change the Mac PDF viewer should expose supported tools in one row, open the existing inspector or dialog, and keep commands accessible on narrow windows and in large-document reading mode. Verify keyboard dismissal of the tool menus, document focus, page navigation and a native window capture. The change uses existing PDF commands and has no dependency or document migration. The previous Mac bundle provides rollback.

## Nitro reference

[Nitro’s full toolbar](nitro-toolbar.png) · [Sidebar](sidebar.png) · [Drawing](drawing.png) · [Highlight](highlight.png) · [Markup](markup.png) · [Forms](forms.png)

Nitro’s Drawing menu offers freehand and shape creation. Its Forms menu creates fields. Azeo’s Objects control opens its existing page-object editor, and Forms opens its fill/flatten inspector. Azeo’s region highlighter and notes are available directly from the toolbar. Freehand drawing, Nitro’s highlight styles and form-field creation remain outside the current Azeo tool set.

## Azeo on macOS

[Installed workspace](azeo-window.png) · [Open Markup menu](azeo-markup.png)

Sidebar toggles the pane and its disclosure selects thumbnails or the table of contents. Zoom In and Zoom Out step between 25% and 200%. Scale also offers Fit Page and Fit Width. Enter a page number and press Return to jump. More retains access to tool commands in narrow windows. Focus view switches to reading controls and restores the toolbar when closed. The extra file and export controls can be opened from View.

| Verification command | Observed result |
|---|---|
| `npm --prefix apps/desktop run build` and `node --test apps/desktop/tests/*.test.mjs` | Frontend built and all 9 tests passed. |
| `.venv/bin/python -m pytest -q` | 140 passed, 14 optional tests skipped. |
| `cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol` | 11 tests passed. |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --menus` | Single-row layout, zoom in/out geometry, keyboard dismissal, note and form inspectors, disabled Compare and the compact More menu passed in the Mac shell. |
| Same native runner with `--focus-view` | The PDF canvas measured 611 CSS pixels high with default controls at a 1,120-pixel window width, and 621 in Focus view. |
| Same native runner with default arguments and `--large-pdf` | General editor checks passed. The 5,000-page file opened and the viewer reached pages 1, 510, 1,020, 2,500 and 5,000. |

The installed ARM64 development bundle passed `codesign --verify --deep --strict`. Its executable matched the packaged build. The packaged worker reopened the 5,000-page fixture and rejected 5,001 pages. Archive SHA-256 was `1932cab72201eb2425e78683576b069b763587d9c792ec1cdd1c1818f1ef82aa`. Native Windows qualification remains pending.
