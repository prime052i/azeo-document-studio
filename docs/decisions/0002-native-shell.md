# Desktop shell and document commands

## Scope and acceptance

The browser baseline has one PDF session and browser downloads. Milestone 0.3 adds a Tauri 2 shell, bundled React workspace, native File and Edit menus and open/save panels, document tabs with independent state, keyboard navigation and scalable layout. Exercise selection, cancellation, switching, closing and PDF export through the existing adapters. Collect macOS and Windows evidence separately.

## Boundaries

Rust owns native dialogs, document IDs, immutable input snapshots, output publication and window lifecycle. The webview receives display names, document metadata and the requested render. Its IPC interface takes document IDs and typed arguments. The shell loads bundled local assets. Python calls the 0.2 adapters through a fixed versioned process interface. All operations serve the existing trusted-local-document workflow. Worker sandboxing and signed distribution have separate roadmap gates.

Keep the browser entry point available for rollback. This milestone introduces no persistent project schema. Lock Rust and frontend dependencies and record build prerequisites. Desktop application data stays local.

## File and process contract

The trusted host accepts paths only from OS document-open requests and native file panels. Rust assigns session IDs, snapshots up to 50 MiB per PDF and reads up to 2 MiB per Markdown file. The PDF adapter receives protocol version 1, one of three operation names (inspect, render or export), host-allocated input/output paths and the zero-based page index. Rust launches the bundled executable directly, enforces a 120-second operation deadline and bounds returned bytes. The React workspace serializes page-render requests and skips stale results.

Save As writes a temporary file in the destination directory, syncs it, checks for changes since selection and publishes it by rename. Open sources are protected. Existing destinations use the native overwrite confirmation. Markdown tab and window closure request a native discard confirmation for unsaved drafts. Process isolation here provides a separate address space. OS-level filesystem/network restrictions, hard memory quotas and crash recovery belong to 0.7.

## Dependencies and rollback

Tauri and its JavaScript API use MIT or Apache-2.0 terms. React and rfd use MIT. Cargo.lock and package-lock.json capture the resolved desktop dependencies. PyInstaller 6.22.3 is a build-only dependency with a bootloader distribution exception. Its exception preserves the obligations of the bundled Python, parser and PDFium licenses. Full bundled notices, SBOM and release signing remain distribution gates. [PyInstaller license](https://pyinstaller.org/en/stable/license.html)

The app runs bundled frontend assets without a loopback server. An embedded browser-server approach would add a network and session-authentication boundary. The app exchanges opaque IDs with the webview and binary page bytes over Tauri IPC. Switching back to the browser baseline requires no migration. Use `python run.py` and open the source files or exported ZIP normally.
