# Document icons and Open With

The previous Mac build advertised PDF and Markdown without icon files. Its Open dialog accepted DOCX, XLSX and PPTX, but Finder did not offer the installed Azeo app for those documents. This change covers the formats Azeo can read. HTML and HTM use the user's browser association.

![The five packaged Azeo document icons for PDF, Markdown, Word, Excel and PowerPoint](document-association-icons.png)

The preview shows the actual 128-pixel resources in the Mac bundle. Each format has a color, a distinct symbol and a file extension label at larger sizes. The 16- and 24-pixel artwork uses the symbol and color band. Regenerate the assets on macOS with `.venv/bin/python apps/desktop/src-tauri/icons/generate_documents.py`. It uses the existing Pillow and ReportLab installations, the Vera Bold font and Apple's iconutil.

## Installation checks on macOS ARM64

- The ad-hoc signed development bundle passed `codesign --verify --deep --strict`. The packaged worker passed PDF inspection, rendering, mapped Markdown export and edited-PDF reopen. The document-title development archive is the rollback build. There is no data migration.
- Before and after installation, AppKit resolved eight authored sample files. Preview handled PDF, Azeo handled both Markdown extensions, Microsoft Word, Excel and PowerPoint handled their formats, and Chrome handled HTML and HTM. After registration, Azeo also appeared in Open With for all three Office formats. Using the macOS open-file event on a DOCX, XLSX and PPTX opened each file as an imported Markdown draft.
- Launch Services registered the type-specific icon resources for all five formats. Finder chooses the displayed artwork. On this Mac the system icon query still returned its existing text-document artwork for the sample Markdown file. The test preserved the user's default apps. [Apple's file icon selection documentation](https://developer.apple.com/library/archive/documentation/FileManagement/Conceptual/FileSystemProgrammingGuide/FileSystemDetails/FileSystemDetails.html)
- `.venv/bin/python -m pytest -q tests/test_document_icons.py` passed. It checks extension registration and decodes the committed ICNS and ICO assets. The complete `.venv/bin/python -m pytest -q` passed 141 tests with 14 optional skips.
- The Windows NSIS hooks add format-specific Open With registrations and remove Azeo's entries on uninstall. Native Windows installation and Explorer display remain pending.
