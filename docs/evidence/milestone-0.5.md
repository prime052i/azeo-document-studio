# Native Markdown authoring

## Scope and acceptance

The desktop at 0.3 edits a UTF-8 source string. Native preview, structured edits, relative images and synchronized selection need an implementation. Keep that source authoritative and parse it with CommonMark positions plus table and math extensions. Visual edits replace only the selected source range. Untouched syntax, whitespace and line endings must survive save and reopen.

Exercise headings, emphasis, lists, code, tables, equations, local images, links, raw HTML, duplicate blocks, escaped punctuation and CRLF. Verify source → visual → source changes, undo and redo, tab switching and keyboard access in the actual webview. Loading a document must not activate links or retrieve network resources. Relative image reads must remain inside the opened document's directory and use bounded, recognized raster formats.

The proposed parser and math renderer run in the bundled webview. Inspect the resolved licenses, integrity hashes and production advisories before retaining these dependencies. A revert and rebuild restores the source-only editor. Markdown files have no schema migration.

## Implementation and limits

The native editor stores the original source string, including mixed line endings. CommonMark, GFM table and math nodes carry UTF-16 source offsets. A visual change splices its node into the source, reparses it and compares the resulting tree with the requested change. A structural mismatch produces an actionable error. Source and visual changes share a per-tab history with a 100-edit limit and a retained text budget. The split view maps blocks to source ranges and offers proportional scroll synchronization.

Visual editing covers single-line text, table cell text, inline and display math and inline image properties. Reference-style assets render when their definition is available. Structural table operations, block insertion, multiline visual editing, diagram and citation processors, and asset import remain open. The source view supports the full document. Visual parsing accepts up to 200,000 characters, 10,000 nodes and 64 levels. The native shell opens UTF-8 files up to 2 MiB.

Raw HTML and unsupported nodes render as text. Document links stay inert. The bundled KaTeX module loads on demand, produces MathML locally, disables trusted commands and limits macro expansion. The Rust host opens PNGs relative to a directory capability captured from the Markdown document. It rejects invalid paths, bounds input to 8 MiB and four megapixels, and decodes static PNG pixels before returning a fresh image. Preview considers the first 16 image references. Source bytes remain available for unsupported assets.

## Verification

Apple M6, macOS 27.2.1 ARM64, local Tauri/WebKit development build. The frozen PDF worker and native viewer checks from milestone 0.4 run in the same smoke test.

- `node --test apps/desktop/tests/markdown-model.test.mjs apps/desktop/tests/viewer-data.test.mjs` passed five tests. The editor cases cover repeated table text, escaped punctuation, CRLF, undo branching, unsupported structural edits, equations and image paths with spaces.
- `npm ci --ignore-scripts`, `npm run build` and `npm audit --omit=dev` in apps/desktop passed. The production npm audit reported zero known vulnerabilities.
- `cargo test --locked --features custom-protocol markdown_assets` in apps/desktop/src-tauri passed the capability test for nested relative paths, missing/corrupt PNGs, Windows device names, absolute paths, external URLs and a symlink outside the document folder.
- `python -m pytest -q` passed 32 tests with the existing Starlette TestClient deprecation warning.
- `cargo build --locked --features custom-protocol,native-smoke` followed by `python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` passed on macOS. The real webview opened a document with CRLF, a table, emphasis, an equation, a local PNG, a remote reference and raw HTML. It exercised split selection, visual edits, history, math rendering, local asset display and Save As. The harness reread both files and compared every byte. The only changes in the saved copy were the four edited nodes.

## Dependency review

Pinned the Markdown parser, extensions, string utility and KaTeX in the frontend lockfile. The registry metadata for the 56 production package entries reports MIT for 55 and Apache-2.0 OR MIT for one. The math syntax extension also declares a KaTeX dependency. The npm override resolves both references to 0.19.1. Reviewed its integrity lock and verified a clean install and audit. [Parser](https://github.com/syntax-tree/mdast-util-from-markdown) and [KaTeX options](https://katex.org/docs/options.html).

Rust uses cap-std 4.0.3 for relative file access and the already locked png 0.18.1 for pixel decoding. Cargo.lock contains checksums. `cargo metadata --locked --format-version 1` reports MIT or Apache options for cap-std and most related crates. The Windows winx crate declares Apache-2.0 with the LLVM exception. Packaging notices, whole-product license review, independent accessibility testing and Windows execution remain open. Rollback is a revert and rebuild. Existing Markdown files open in the source-only baseline.

## Local package

The local Apple Silicon development archive is `apps/desktop/build/Azeo-Document-Studio-0.5-dev-macOS-arm64.zip`, SHA-256 `86d196e50d219917e5dda8f18aa565257929706dc67db2d480d0758c78424805`. Built with `npm run bundle -- --bundles app`, sealed the outer app with `codesign --force --sign -`, archived and re-extracted with `ditto`. Both `codesign --verify --deep --strict` and `python apps/desktop/tests/check_packaged_worker.py` passed on the extracted files. The Rust full suite passed all four tests. Formatting and Clippy with warnings denied passed. This is a local ad-hoc build. The versioned product release remains gated.

The optional `--capture docs/evidence/macos-markdown-split.png` argument captured the tested macOS window. [Native split view](macos-markdown-split.png)
