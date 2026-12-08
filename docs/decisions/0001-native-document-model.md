# Native document model and Markdown source map

## Scope and acceptance

The 0.1 package records page numbers and text but loses the location of native lines and tables. Extend CV-01 with a typed extraction adapter shared by the existing routes and exporters. Verify all four quarter-turns, translated media/crop boxes, mapping back to PDF coordinates, page image alignment, repeated text, a page without text and a 0.1 package upgrade. Reopen output through the API. Keep the original and existing ZIP members readable with their existing contracts.

## Decision

Add `document-model.json` with schema version 1.0.0 and identify it in the manifest. Replacing the existing `document.json` array would break existing consumers. Each canonical page contains document-local stable IDs for its native lines, detected tables and rendered page asset. Document identity is the SHA-256 of the source bytes. Geometry uses PDF points from the top left of the rotated visible page. Preserve the original boxes, user unit and PDF-to-page affine transform. Preserve off-crop text and flag it. Associate blocks and page images with half-open Unicode code point offsets in the exact packaged Markdown.

Reuse pypdf, pdfplumber and PDFium. The minimum supported pdfplumber is 0.11.9. It includes the media-origin coordinate correction and pins pdfminer.six 20251230, which contains the upstream CMap security fix. The tested libraries use existing dependency licenses. Retain their license notices when distributing. [pdfplumber changelog](https://github.com/jsvine/pdfplumber/blob/stable/CHANGELOG.md) · [upstream security advisory](https://github.com/pdfminer/pdfminer.six/security/advisories/GHSA-f83h-ghpp-7wcc)

Schema validation uses jsonschema in the development environment. The application uses existing runtime libraries. Bound extracted glyphs, expanded table cells and total uncompressed package bytes. Parsers still run inside the local application process.

## Compatibility and rollback

Keep the 0.1 extraction response, Markdown page structure and Office modes. Emit contiguous rows for GFM tables so the existing preview renders them. To upgrade a 0.1 package, re-export its original source.pdf into a new ZIP and keep the older package, including any manual edits. Legacy JSON alone lacks geometry. Earlier readers can continue reading the original members. Rolling back the writer requires no data conversion.

## Worker isolation decision for the next worker milestone

Keep parsing behind the bytes-to-document adapter so it can move to a supervised process. Before untrusted-input support, the host must own file handles, enforce memory/time/output budgets and terminate stalled workers. Exchange versioned metadata and bounded artifact handles over private IPC. Qualification requires crash, cancellation, denied network/file access and cleanup tests on both platforms. The in-process implementation only supports the existing trusted-document workflow.
