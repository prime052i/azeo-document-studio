# 0.22 Document comparison, library search and batch work

## Scope and acceptance

Compare two explicitly selected PDFs and align unchanged pages around insertions and deletions. Report text and sampled visual changes independently, identify uncertain alignments and preserve both inputs. Test page insertion, deletion, a text-only change, a graphics-only change, a repeated page and an unequal replacement block. Record the resolution of the visual comparison.

Build an opt-in local index with page references, explicit removal and transactional indexing. Exercise interrupted batches, document replacement and bounded search. Search content stays on the user's computer. Reuse existing PDF adapters and the standard library. Rollback removes additive tools and leaves originals intact.

## Comparison and search

The comparison uses native PDFium text and rotated RGB page previews rendered at 384 pixels on the longer edge. Exact page matches anchor the alignment. A single replacement between anchors yields independent flags for text, appearance and size, plus a changed pixel rectangle where the previews have matching dimensions. A longer unmatched replacement is reported as unpaired. Repeated pages with differing occurrence counts are marked ambiguous. This profile does not determine object identity or detect every difference at print resolution.

The command-line library requires explicit initialization and file selection. It stores filenames, content hashes and native page text in a local SQLite FTS5 database. A batch can contain up to 32 PDFs. Each file is a separate transaction. A failed item leaves earlier successful items searchable, and retrying the batch recognizes a previously indexed digest. Search returns up to 100 matching pages. Fielded queries, an encrypted library, library GUI and general batch conversion remain open. Forgetting removes an entry from search. Forensic erasure of disk blocks and backups is outside this operation.

## Verification on Apple Silicon

- `python -m pytest -q tests/test_library.py tests/test_pdf_compare.py` passed five tests. The fixtures cover insertion, deletion, repeated pages, an ambiguous replacement, invisible text and a graphic-only change. A simulated failure between document and FTS writes rolled back both. The batch retained its previously committed file and succeeded on retry.
- The warm-index measurement used 100 generated documents with ten native-text pages each. A two-term query returned ten page references. Across 100 searches on SQLite 3.54.1 the median was 0.159 ms and the 95th percentile was 0.669 ms. These figures describe this corpus and host.
- Chrome 158.0.8127.108 completed `python tests/browser_markdown_smoke.py <port> --compare`, displaying an insertion and a subsequent graphics-only change. The TypeScript production build, six Node tests, eleven Rust tests and all-target/all-feature Clippy passed.
- The extracted, ad-hoc sealed macOS archive passed deep strict signature verification and `python apps/desktop/tests/check_packaged_worker.py <worker> --compare --signatures`. An independent invocation using the actual macOS Seatbelt profile and grants for the two snapshots also returned the expected three page rows. Archive SHA-256 is `7ed4a87e6a37aef73457e4f301a782e0a3e45aca88ed83e423896e2f5dcad28a`.
- `caffeinate -i python apps/desktop/tests/run_native.py <smoke-binary> --compare` timed out waiting for two documents and the initial rendered page. A rerun reached the harness timeout. The macOS login session reported a locked screen during diagnosis. The native interactive comparison and Windows gates remain pending.
- `.venv/bin/python -m pytest -q` passed 133 tests with 14 optional skips. The layout, OCR and signing environment passed all 147 with `AZEO_OCR_MODELS=/tmp/azeo-ocr-10-models python -m pytest -q`. The installed `azeo-library` executable initialized a fresh index, added a generated PDF, returned its page reference, listed the document and removed it from subsequent searches.
