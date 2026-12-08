# 0.8 native layout and Docling qualification

## Scope and acceptance

The 0.2 adapter maps native lines to Markdown. Side-by-side columns can share a line, so its extraction order can interleave paragraphs. Establish a separate, reproducible native-layout export profile using Docling Parse word geometry. Preserve the default export for existing callers, the exact source and the page evidence. Qualify a bounded horizontal left-to-right subset with independently specified expected text, order and geometric regions. Record unsupported layouts, missing native text and fallback decisions in the exported evidence. Verify a request with the optional provider unavailable returns an actionable error. Use synthetic documents and run offline.

Evaluate the pinned parser and core in a separate development environment. This profile uses native content and requires no model weights. Distribution and independent corpus qualification require separate evidence. Rollback must preserve old package readers and the default conversion contract.

## Contract and implementation decision

The profile adds a separate reading-order file and a versioned word/block map to the existing ZIP. Keeping the original Markdown and its source map together preserves the indexes used by 0.2 clients. The profile records engine versions, source digest, page-relative coordinates and the half-open output range for every emitted text block. Fallback blocks link to native lines, and image-only output links to the page PNG. Revert this increment and rebuild the earlier adapter to roll back. Older packages require no rewrite.

Docling Parse materializes native word cells one page at a time. The adapter releases each decoded page and checks limits of 20,000 words per page, 100,000 per document and 500,000 word characters per document. Within candidate two-column regions it checks aligned rows and finds a low-overlap vertical strip. Each column is read from top to bottom between spanning lines. Disagreement over non-whitespace character coverage, vertical text, ambiguous geometry or detected tables preserves the baseline order with a review reason. The coverage check compares character counts. It cannot establish semantic accuracy.

## Independent authoring evidence

The W3C PDF3 Word and OpenOffice examples supply a source document and its PDF for the same two-column text. The comparison reads DOCX or ODT paragraphs in authoring order and interprets their stored bullet/number definitions. It compares all emitted non-whitespace characters in sequence, including list labels. It checks neither exact whitespace nor paragraph boundaries. The external files were used in a temporary directory. [W3C PDF3 examples](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF3.html)

| Independent source | PDF SHA-256 | Source SHA-256 | Ordered comparison |
|---|---|---|---|
| Word | `9a3a38c444fa165d2b33af41fb2c90502c52def5c560f5d543afe01d937d6e80` | `45a38ce2ec2965d8b2a7837d9addfb8b3b3ebb61fec73d629224c317b3dfdb83` | all 1,530 nonspace characters matched |
| OpenOffice | `0c8cd5c891e4b39f85f3f3ebea00c8aa56db35ce1f6d04f1ff263dac43e1ff3a` | `9befd1eb22f855ff5b5dce9a7f4fff0171fc780325dd080277b360896700843a` | all 1,516 nonspace characters matched |

Run `python tests/qualify_layout.py <folder>` with the four files from examples 1 and 2. The initial OpenOffice result interleaved columns across a narrow, ragged gutter. The regression fixture covers staggered baselines and varying line ends. Re-ran the exact ordered comparison on both source/PDF pairs after the correction. These two examples use similar prose and cover a small layout family.

The synthetic conversion exercise additionally covers nonmonotonic PDF paint order, spanning text, repeated strings, signs and decimals, page images, translated crops and user units. Each projected word on the labeled single- and two-column pages belongs to one block with a verified output range. A rotated page preserved its native fallback. The HTTP integration test exercises the actual profile selector and export endpoint with outgoing socket connections disabled.

## Dependencies and limits

The optional provider pins Docling Parse 7.28.0 and Docling Core 2.110.0. Both declare MIT for their packages. The resolution includes third-party native binaries and licenses, including the NumPy license expression and the MPL-2.0 certificate package. The inventory records distribution metadata and hashes for the 38 wheels in the profile dependency closure resolved with the project on CPython 3.13 for macOS ARM64. This profile does not use model weights. Bundled third-party notices, platform wheels and redistribution review remain release gates. [Parser distribution](https://pypi.org/project/docling-parse/7.28.0/) [Core distribution](https://pypi.org/project/docling-core/2.110.0/) [Wheel inventory](docling-cp313-macos-arm64.tsv)

The heuristic does not qualify multilingual or vertical flow, footnotes, general clipping, mixed graphics or arbitrary column layouts. The local browser remains a trusted-input development tool. macOS workers inherit the 0.7 controls. Native Windows execution remains pending by user direction.

## Executed checks on macOS 27.2.1 ARM64

- Installed `.[dev,layout]` in an isolated CPython 3.13 environment. `python -m pytest -q tests/test_native_layout.py` passed five cases. `python -m pytest -q` passed 47 tests with the existing Starlette deprecation warning. In the baseline environment the same full command passed 44 tests and skipped three tests requiring the optional provider.
- `python tests/qualify_layout.py /tmp/azeo-layout-08-w3c` passed both source/PDF pairs. `python tests/browser_markdown_smoke.py <port> --layout` passed in Chrome 158.0.8127.108 against the loopback server. It selected the profile, downloaded the ZIP and checked mapping for the repeat-text page.
- `npm --prefix apps/desktop run build` passed. `node --test apps/desktop/tests/*.test.mjs` passed six tests. From the Tauri manifest, `cargo test --locked --features custom-protocol` passed ten tests and `cargo clippy --locked --all-targets --all-features -- -D warnings` passed.
- Built the pinned local adapter with `python apps/desktop/engine/build.py --layout` and the shell with `cargo build --locked --manifest-path apps/desktop/src-tauri/Cargo.toml --features custom-protocol,native-smoke`. `python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop --layout` selected the checkbox in the real webview and exported through the supervised worker. Reopened the ZIP, recovered the exact six lines in column order and verified the original bytes and normal temporary-directory cleanup.
- Built with `npm --prefix apps/desktop run bundle -- --bundles app`. The local Apple Silicon development archive is `apps/desktop/build/Azeo-Document-Studio-0.8-dev-macOS-arm64.zip`, SHA-256 `35368d6f85b93728a3aca2d8b704c2b376b3571b2a27802e927f066686719135`. Sealed the outer bundle ad hoc, extracted it with `ditto` and ran `codesign --verify --deep --strict`. Running `python apps/desktop/tests/check_packaged_worker.py <extracted-worker> --layout` passed optional layout export and baseline inspection, rendering, package and edited-copy checks.
- Rebuilt the standard worker without the layout extra and ran the native `--pdf-edits` suite. It passed cancellation, revision history, page edits, merge and independent Save As reopen. The checkout's generated worker uses this standard configuration. The 0.8 local archive contains the layout-enabled configuration.
