# Desktop workspace redesign

The previous toolbar put the brand, file actions, security tools and export settings in a single row. The thumbnail dock could only be toggled at compact widths, and the PDF edit controls took space above the page.

The Mac redesign groups document actions in an icon toolbar, keeps open documents in a tab strip and provides a collapsible page sidebar and contextual edit inspector. Acceptance covers opening a PDF, toggling page thumbnails, selecting an edit tool, exporting, switching to Markdown and navigating a 5,000-page document in reading mode. Use a synthetic document to capture the native window. No dependency or storage changes are required. The preceding large-PDF development bundle is the local rollback.

## Mac interface

Nitro PDF Pro for Mac documents a toolbar button for its left sidebar and an inspector for contextual properties. Azeo uses those patterns for its own thumbnails, outline and PDF editing controls. [Nitro sidebar guide](https://www.gonitro.com/user-guide/mac/article/sidebar) · [Nitro inspector guide](https://www.gonitro.com/user-guide/mac/article/inspector)

![Native Mac workspace showing document tabs, toolbar, page thumbnails and PDF edit inspector](macos-workspace-inspector.png)

The screenshot shows a generated fixture in the macOS ARM64 test build. Visible labels name the icon buttons. The sidebar button exposes its expanded state to assistive technology. Native keyboard checks covered tab navigation, Find, text selection, Cancel and Save As. The narrow-window check used an 820 × 620 window at 200% webview zoom. Windows and VoiceOver interaction remain unverified.

## Commands

Run the following from the repository root with the desktop toolchain and bundled engine available. This Mac used `CARGO_TARGET_DIR=/tmp/azeo-native-03-target` and `DEVELOPER_DIR=/Applications/Xcode-27.2.0.app/Contents/Developer`.

| Command | Result |
|---|---|
| `npm --prefix apps/desktop run build` | TypeScript and Vite build passed |
| `node --test apps/desktop/tests/*.test.mjs` | 6 passed |
| `.venv/bin/python -m pytest -q` | 140 passed, 14 optional checks skipped |
| `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models /tmp/azeo-layout-08-env/bin/python -m pytest -q` | 154 passed |
| `cargo test --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol` | 11 passed |
| `cargo build --manifest-path apps/desktop/src-tauri/Cargo.toml --locked --features custom-protocol,native-smoke` | Built the native test application |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` | Sidebar toggle, outline, search, selection, zoom, Markdown edits and native dialogs passed |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --pdf-edits --capture docs/evidence/macos-workspace-inspector.png` | Edit inspector, annotations, page operations, history and Save As passed |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --large-pdf` | Opened a 5,000-page document and verified search and navigation through page 5,000 |
| `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --word-semantic` | Cancelled and completed a Word export from the grouped toolbar, then reopened the output |

The local development archive `Azeo-Document-Studio-0.26-workspace-dev-macOS-arm64.zip` has SHA-256 `39475fd614e983a1e793cb9d0e07dc13b20d94d08fe0b7dfc47a1974c40c49e7`. Its worker passed the packaged large-PDF checks. After installation, `codesign --verify --deep --strict "/Applications/Azeo Document Studio.app"` succeeded and the installed application executable matched the built bundle.
