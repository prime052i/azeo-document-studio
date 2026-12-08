# Research and reference register

Use current official docs and pinned versions before implementation. Links are research starting points; model licenses and platform compatibility require explicit re-verification.

- Adobe Acrobat product capability reference: https://www.adobe.com/acrobat/features.html
- PDFium bindings: https://pypi.org/project/pypdfium2/ ; https://github.com/pypdfium2-team/pypdfium2
- pypdf: https://pypdf.readthedocs.io/
- PDF.js: https://github.com/mozilla/pdf.js
- QPDF: https://github.com/qpdf/qpdf ; pikepdf: https://github.com/pikepdf/pikepdf
- Microsoft MarkItDown: https://github.com/microsoft/markitdown
- Docling: https://github.com/docling-project/docling
- MinerU: https://github.com/opendatalab/MinerU
- Marker: https://github.com/datalab-to/marker
- PaddleOCR: https://github.com/PaddlePaddle/PaddleOCR
- Tesseract: https://github.com/tesseract-ocr/tesseract
- olmOCR: https://github.com/allenai/olmocr
- OmniDocBench: https://github.com/opendatalab/OmniDocBench
- Pandoc: https://pandoc.org/MANUAL.html
- Tauri: https://v2.tauri.app/ ; Qt/PySide alternative: https://doc.qt.io/qtforpython-6/
- CommonMark: https://commonmark.org/ ; GFM: https://github.github.com/gfm/
- PDF Association: https://pdfa.org/ ; veraPDF: https://verapdf.org/
- Codex skills: https://learn.chatgpt.com/docs/build-skills ; https://github.com/openai/skills
- Python OOXML writers: https://python-docx.readthedocs.io/ ; https://openpyxl.readthedocs.io/ ; https://python-pptx.readthedocs.io/

Licensing: audit PDFium and bindings, Qt LGPL/GPL/commercial terms if chosen, PyMuPDF AGPL/commercial if considered, OCR/model weights separately from code, fonts, bundled executables, OS SDKs. Do not assume MIT for entire product because MarkItDown is MIT. No project license chosen; owner must decide before public distribution.
