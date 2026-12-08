# Milestone 0.3 desktop verification

December 7, 2026. Development workspace on macOS 27.2.1 ARM64, Python 3.13.18, Rust 1.100.1, Node 26.14.0, npm 11.21.3 and the macOS SDK. Tauri 2.13.0, React 19.3.1, TypeScript 5.9.3, Vite 8.4.1, rfd 0.15.4 and PyInstaller 6.22.3. Git branch `master` has no commits.

## Checks run

| Layer | Commands | Observed result |
|---|---|---|
| Python baseline and adapter | `python -m pytest -q tests/test_desktop_engine.py`, then `python -m pytest -q` in the project venv | 2 targeted cases and 25 total passed. The suite had 23 passing cases before the shell changes. One existing Starlette TestClient deprecation warning. |
| Frontend | `npm run build` in apps/desktop | Strict TypeScript check and Vite build passed. HTML, JavaScript and CSS embedded from an explicit file list. |
| Rust host | `cargo test --locked --features custom-protocol`, `cargo fmt --check`, `cargo clippy --locked --all-targets --all-features -- -D warnings` in src-tauri | 2 host tests passed, formatting and lint passed. Covered UTF-8, tab cap, stale IDs, preserving open originals, conflicting writes and atomic output. |
| Dependency check | `npm audit --omit=dev` | Registry reported zero vulnerabilities for production npm dependencies. Full Python, Cargo and redistribution review remains open. |
| Native WebKit | `cargo build --locked --features custom-protocol,native-smoke`, then `python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` from the repository root | Native run passed. Loaded two documents, rendered PDF pages, exercised Page Down and arrow-key tab selection, retained edits and view state, checked discard and keep-editing, and reopened the exported ZIP to verify the original and schema. |
| Cocoa and layout | Same native run | AppKit dispatched Cmd+O through the actual menu. The native open and save panels opened and cancelled. Tested a 1120×760 window at normal zoom and 820×620 at 200% WebKit zoom. The available monitors reported backing scale 1. |
| Browser regression | `python tests/browser_markdown_smoke.py 55706` against a temporary loopback server | Chrome 158.0.8127.108 passed open, render, extract, table preview, export and close. |
| macOS bundle | `python apps/desktop/engine/build.py`, then `npm run bundle -- --bundles app` in apps/desktop | Native application and bundled PDF adapter built. The app launched after ZIP extraction and opened a Markdown file and three-page PDF. [Window capture](desktop-0.3/macos-workspace.png) |

The repeated native test uses the real webview, native panels and packaged engine. It supplies a temporary destination at the picker boundary for the successful write. During development a save through the native panel also produced the expected ZIP. AppKit's remote save panel could not be driven reliably to accept a file programmatically. The automated cancellation and export checks record those stages separately. The optional interactive test uses the system picker for acceptance by setting `AZEO_SMOKE_INTERACTIVE=1` and selecting the proposed Calibration.zip in the test folder. These hooks compile only with `native-smoke`.

## Packaged application

The local Apple Silicon archive is `apps/desktop/build/Azeo-Document-Studio-macOS-arm64.zip`. Its SHA-256 is `9a21b7dce54e5289994388646070c6758f9c9be676564a28bf41d6c5c0588b99`. Build outputs are ignored by Git. Set `CARGO_TARGET_DIR=/tmp/azeo-native-03-target` to use the same Cargo output layout. On this host the build selected Xcode through `DEVELOPER_DIR=/Applications/Xcode-27.2.0.app/Contents/Developer`.

For this local build, Tauri assembled the app, then `codesign --force --sign - "$app"` sealed the outer bundle while preserving the PyInstaller worker signature. Used `ditto -c -k --norsrc --keepParent "$app" "$archive"` and re-extracted the ZIP with `ditto -x -k "$archive" "$destination"`. Both `codesign --verify --deep --strict "$extracted_app"` and `python apps/desktop/tests/check_packaged_worker.py "$extracted_app/Contents/MacOS/azeo-engine"` passed. The worker check independently inspects, renders and exports the synthetic fixture, then reopens the ZIP and verifies its source bytes and model. Signing every executable with an ad-hoc hardened identity prevented loading the frozen Python library in an earlier packaging attempt. Developer ID signing and notarization require separate qualification with matching identities for the bundled libraries.

Windows verification is pending by user direction. The manual native CI workflow has been prepared and has not run remotely. Physical high-DPI and mixed-monitor switching, VoiceOver/UIA, dirty-session crash recovery, restricted worker permissions, and signed distribution remain open. The Mac tests used trusted synthetic documents.
