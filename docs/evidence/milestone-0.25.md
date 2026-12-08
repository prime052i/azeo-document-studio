# 0.25 Local virtual PDF printer

Qualify an OS-visible macOS destination, scoped to the installing account. Print a generated document through the real CUPS scheduler, recover its PDF into a private inbox and check the resulting pages independently. Verify ownership, bounded input, duplicate-safe capture, removal and reinstall. Keep the native Windows service and signing gate pending per the project decision. Production signing and redistribution require separate qualification.

## macOS implementation

A user-restricted, unshared CUPS PDF queue holds submissions by default. A per-user launch agent runs a compiled helper every ten seconds. It contacts the system scheduler over its Unix-domain socket, retrieves only held jobs belonging to the current account and publishes files in the owner's private Print Inbox. Each output uses the scheduler's job UUID and document number. The helper releases the job to the null device only after successfully publishing and syncing its documents. It checks the bytes of an existing result before acknowledging a retry. New capture files are private and cannot overwrite existing files.

This profile captures submitted PDFs up to 50 MiB per job with single-copy, one-up settings. Compose page ranges, imposition and copies before submission. Unsupported input, incompatible job options or a full inbox leave the job held. Keep the queue's hold setting and allow the helper to release jobs. Manually releasing a job in Print Center sends it to the null device. Captured PDFs appear in Finder for opening in Studio. Removal preserves all captured files and refuses a queue containing outstanding jobs.

The Mac implementation uses the OS CUPS library and launchd. No new redistributable driver or external service is required. Windows offers the separate Print Support Virtual Printer workflow contract and requires a Windows package and native spooler qualification. [Microsoft design guide](https://learn.microsoft.com/en-us/windows-hardware/drivers/devapps/print-support-app-v4-design-guide)

## Qualification

On macOS 27.2.1 arm64, the current user provisioned the queue and agent without changing the default destination. The source C helper built with `xcrun clang -Wall -Wextra -Werror -O2 ... -lcups`. A temporary app with a local code signature supplied the helper. `python apps/desktop/tests/qualify_macos_printer.py` printed a generated two-page PDF through the real scheduler. The recovered file matched the original bytes, both text labels reopened with pypdf, the file was private, and the submitted job left the active queue. Removing the qualification installation removed the queue and agent. Windows, Developer ID distribution and notarization remain open.
