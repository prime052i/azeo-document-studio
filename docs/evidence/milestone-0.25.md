# 0.25 Local virtual PDF printer

Qualify an OS-visible macOS destination, scoped to the installing account. Print a generated document through the real CUPS scheduler, recover its PDF into a private inbox and check the resulting pages independently. Verify ownership, bounded input, duplicate-safe capture, removal and reinstall. Keep the native Windows service and signing gate pending per the project decision. Production signing and redistribution require separate qualification.

## macOS implementation

A user-restricted, unshared CUPS PDF queue holds submissions by default. A per-user launch agent runs a compiled helper every ten seconds. It contacts the system scheduler over its Unix-domain socket, retrieves the installing account's held jobs and recently completed PDF jobs from the local spool and publishes files in the owner's private Print Inbox. Each output uses the scheduler's job UUID and document number. The helper releases the job to the null device only after successfully publishing and syncing its documents. It checks the bytes of an existing result before acknowledging a retry. A private receipt records each delivered job, so moving a captured PDF does not trigger another delivery. New capture files are private and cannot overwrite existing files.

This profile captures submitted PDFs up to 50 MiB per job with single-copy, one-up settings. Compose page ranges, imposition and copies before submission. Some macOS applications explicitly submit jobs without a hold. The helper retrieves those documents from CUPS completed-job storage while the scheduler retains them. Unsupported input, incompatible job options or a full inbox leave held jobs pending. An incomplete delivery produces a job-specific notice in the inbox. A completed spool file that expires before capture requires resubmission. Captured PDFs appear in Finder for opening in Studio. Removal preserves all captured files and refuses a queue containing outstanding jobs.

The Mac implementation uses the OS CUPS library and launchd. No new redistributable driver or external service is required. Windows offers the separate Print Support Virtual Printer workflow contract and requires a Windows package and native spooler qualification. [Microsoft design guide](https://learn.microsoft.com/en-us/windows-hardware/drivers/devapps/print-support-app-v4-design-guide)

## Qualification

On macOS 27.2.1 arm64, the current user provisioned the queue and agent without changing the default destination. The source C helper built with `xcrun clang -Wall -Wextra -Werror -O2 ... -lcups`. A temporary app with a local code signature supplied the helper. `python apps/desktop/tests/qualify_macos_printer.py` printed a generated two-page PDF through the real scheduler. The recovered file matched the original bytes, both text labels reopened with pypdf, the file was private, and the submitted job left the active queue. Removing the qualification installation removed the queue and agent. Windows, Developer ID distribution and notarization remain open.

A native AppKit drawing exposed an explicit no-hold submission on this Mac. The installed capture agent now recovers that path from the retained CUPS document. The installed AppKit and CLI fixtures were independently reopened. A subsequent helper run did not recreate moved or removed output. No network listener was added.
