# 0.7 native worker qualification

## Scope and acceptance

At 0.6, native inspect, render, edit and export launch individual adapter processes. Each viewer keeps a worker per revision. The host caps output reads and wall time. A timeout kills only the immediate child, while the frozen adapter starts a second process. The adapter inherits the desktop environment and file permissions.

Exercise the packaged adapter with a private runtime directory, read grants for each request input, a single output grant and denied network access on macOS. Check permission denial on an unrelated synthetic file, process-tree cleanup, bounded output and normal viewer/export/edit behavior. Exercise bounded scheduling, cancellation before publication, recovery and follow-up work through the desktop. Record platform and resource limits separately. Existing archives and source files remain readable by the previous commit for rollback.

## Native host

Each macOS worker receives a read-only PDF snapshot and any required edit request and merge input. A one-shot worker can write its preallocated output. It has a separate owner-only runtime directory for the frozen Python loader. Its environment is constructed by the host. The fixed Seatbelt profile imports macOS runtime rules and denies network operations. It permits the freezer to fork, use its startup semaphore and map libraries in the temporary runtime. Both persistent viewers and one-shot operations use the same supervisor. No dependencies or model weights were added.

One-shot operations share two running slots and a FIFO queue of eight waiting requests. A queue wait or one-shot execution has a 120-second deadline. Each viewer response also has a 120-second deadline. Unix workers inherit hard ceilings of 120 CPU seconds per process and 144 MiB per file. On macOS the monitor samples a process group for up to eight processes and 768 MiB summed RSS. It checks the runtime directory for up to 4,096 entries and 384 MiB of logical file data. The sampling interval is at least 500 ms, so those budgets allow transient overshoot. Output reads retain their operation-specific limits. Idle viewers remain supervised. Worker failures discard partial outputs. A successful cancellation takes precedence over publishing an edit or writing the selected destination.

## Verification on Apple Silicon

The Rust supervisor fixture uses the same launcher as the packaged adapter. A child read its granted input, wrote its result and scratch file, and observed denied access to a sibling, writes to the input, and incoming and outgoing localhost TCP. The test inspected the inherited CPU and file limits. A synthetic worker exit returned code 17. A deadline terminated a parent and its child and removed their runtime. Four sparse scratch files triggered the actual resource watchdog. A subsequent job completed. Queue tests filled both active slots and all waiting positions and exercised cancellation on each side of the publication boundary.

Rollback uses a revert of this increment and a desktop rebuild. Source PDFs, Markdown, exported packages and the document schema retain their earlier formats.

## Qualification boundaries

Windows worker containment and the native Windows run remain open. Seatbelt uses a private OS profile interface and requires testing on each supported macOS version. Developer ID, notarization and distribution sandbox evaluation remain open. CPU limits apply per process, and memory totals can include shared pages more than once. The development browser server has a separate execution path. A forced host exit or power loss can leave temporary data. This increment recovers from worker failure in a running app. Persistent job replay, dirty-session restoration and OCR page checkpoints remain future work.

## Reproduction and results

On macOS 27.2.1 ARM64, with the existing frozen adapter and Xcode 27.2:

- `.venv/bin/python -m pytest -q` passed 42 tests with the existing Starlette warning. `node --test apps/desktop/tests/*.test.mjs` passed six tests. `npm --prefix apps/desktop run build` passed TypeScript checking and built the assets.
- Ran `cargo test --locked --manifest-path apps/desktop/src-tauri/Cargo.toml --features custom-protocol` after targeted `jobs::` and `worker` filters. All ten Rust tests passed. `cargo clippy --locked --manifest-path apps/desktop/src-tauri/Cargo.toml --all-targets --all-features -- -D warnings` passed.
- Built with `cargo build --locked --manifest-path apps/desktop/src-tauri/Cargo.toml --features custom-protocol,native-smoke`. Ran `.venv/bin/python apps/desktop/tests/run_native.py /tmp/azeo-native-03-target/debug/azeo-desktop` in ordinary, `--pdf-edits` and `--benchmark` modes. Cancelling an export created no destination. Cancelling rotation preserved the revision and dirty state. Retrying produced a valid ZIP and a reopened edited PDF. Each run checked its private temp root after normal exit.
- The 100-page navigation run measured first-visit p50/p95 of 54/56 ms and repeat p50/p95 of 56/58 ms at a 50 ms polling interval (ten visits each). The previous viewer measured 52/53 ms for both traversals. Harness wall time was 5.52 s and `/usr/bin/time -l` maximum RSS was 119,291,904 bytes, compared with 4.99 s and 117,456,896 bytes at 0.4. This RSS measurement does not sum the application and all helper processes.
- `npm --prefix apps/desktop run bundle -- --bundles app` produced the Apple Silicon development app. After ad-hoc signing the outer app and extracting the ZIP with `ditto`, `codesign --verify --deep --strict` passed. `.venv/bin/python apps/desktop/tests/check_packaged_worker.py` on the extracted worker passed inspect, render, export and edited-copy reopen. The local archive is `apps/desktop/build/Azeo-Document-Studio-0.7-dev-macOS-arm64.zip`, SHA-256 `d4dc651f0a031e030a8a59d5c7f064ccdbb9547eff0c4fe9dbf2bdb98937a948`.
