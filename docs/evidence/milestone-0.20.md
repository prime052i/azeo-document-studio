# 0.20 Image-only redacted copies and PDF encryption

## Scope and acceptance

Create a separate redacted PDF by rendering every displayed page, replacing selected pixels, and writing a fresh image-only PDF. Preserve displayed page sizes including crop and rotation. Explicitly disclose that text selection, interactive features, original metadata, layers and attachments are discarded. Verify removal with independent extraction, decoded image inspection and an enumerated output-object policy. Test multiple pages, regions, retained visible content and bounded rendering. The original remains protected.

Add password-protected copies with AES-256 and explicit print/copy permission preferences. Test wrong, user and owner passwords and the stored permission flags with an independent reader. Keep passwords out of command arguments, paths, logs and persistent storage. No external services. Rollback removes the additive actions and keeps originals.

## Export contract

The region preview uses displayed page coordinates, including crop and rotation. Only added regions are applied. Every page is sampled at two pixels per PDF point, selected pixels are overwritten in an RGB bitmap, and a fresh document contains those page images. The process drops source text, links, interactive features, signatures, metadata and attachments. It does not preserve vector print quality. The 100-million-pixel aggregate and per-page renderer limits bound the job.

The separate password-protection workflow accepts distinct open and owner passwords of 1–127 printable ASCII characters. It requests AES-256 revision 6 through pypdf's crypto extra. Permission flags specify printing and content copying for compatible readers. The native host sends credentials through the worker's stdin pipe. The browser sends them in an authenticated local POST body. Neither path adds credentials to filenames, URLs, command arguments or an application credential store. Opening protected inputs in the workspace remains outside this milestone.

## Executed checks

- `.venv/bin/python -m pytest -q tests/test_pdf_privacy.py` passed seven cases. The synthetic source contained marked visible text, an attachment, an outline and private metadata. Tests independently reopened both redacted pages with PDFium, found zero text characters, decoded the single image on each page, verified solid black pixels in the selected rectangle and checked retained public pixels. Crop, rotation, multiple regions, reversed bounds and source integrity were exercised. Separate encryption tests checked the output security dictionary, wrong/user/owner passwords and print/copy flags in PDFium. API tests checked authentication and cache control.
- `.venv/bin/python -m pytest -q` passed 128 tests with ten optional skips. The layout/OCR environment passed all 138 tests. Both emitted the existing Starlette warning. The TypeScript production build, six Node tests, eleven Rust tests and all-target/all-feature Clippy passed.
- `python tests/browser_markdown_smoke.py <port> --privacy` previewed an added region, downloaded the redacted PDF and opened a protected copy with the requested password. `caffeinate -i python apps/desktop/tests/run_native.py <smoke-binary> --privacy` exercised both separate native Save As flows and checked the original bytes.
- The extracted, ad-hoc sealed Apple Silicon archive passed deep strict signature verification and `python apps/desktop/tests/check_packaged_worker.py <worker> --privacy --forms --objects`. Archive SHA-256 is `1dc478b995ace5e072b086969ab912c99d2f518b21f7adc0aed4502886a737c6`. Native Windows, an independent security review and broader adversarial-document qualification remain open.
