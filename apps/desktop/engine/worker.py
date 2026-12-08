"""Private desktop adapter. Only the Rust host supplies filesystem paths."""
from contextlib import closing, contextmanager
from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import BinaryIO, Iterator

import pypdfium2 as pdfium
from pypdfium2 import raw

from azeo_document_studio.docling_layout import available as layout_available
from azeo_document_studio.markdown_package import write_package
from azeo_document_studio.native_pdf import MAX_BYTES, MAX_PAGES, PdfInputError, extract_document, inspect
from azeo_document_studio.ocr_models import available_languages
from azeo_document_studio.pdf_edit import Recognize, ReadOnlyPdf, UnsupportedCatalog, apply_edit, parse_edit
from azeo_document_studio.pdf_objects import ObjectEditError
from azeo_document_studio.pdf_renderer import enable_form_appearances, render
from azeo_document_studio.pdf_viewer import document_text, outline, page_layer, raster


class NoNewText(ValueError):
    """The original already contains the available text."""


MAX_VIEW_BYTES = 2 * 1024**3
MAX_VIEW_PAGES = 5000


@contextmanager
def viewer_document(source: Path) -> Iterator[pdfium.PdfDocument]:
    if source.stat().st_size > MAX_VIEW_BYTES:
        raise PdfInputError(13, "PDF viewing supports files up to 2 GiB")
    with source.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise PdfInputError(9, "Missing PDF header")
    try:
        document = pdfium.PdfDocument(source)
    except pdfium.PdfiumError as error:
        if error.err_code == raw.FPDF_ERR_PASSWORD:
            raise PdfInputError(3, "Password-protected PDF") from error
        raise PdfInputError(11, "Unreadable PDF page tree") from error
    with closing(document):
        if raw.FPDF_GetSecurityHandlerRevision(document) >= 0:
            raise PdfInputError(3, "Password-protected PDF")
        if not len(document):
            raise PdfInputError(11, "Empty PDF page tree")
        if len(document) > MAX_VIEW_PAGES:
            raise PdfInputError(14, "PDF viewing supports up to 5,000 pages")
        yield document


def view(doc: pdfium.PdfDocument, operation: str, address: str) -> bytes:
    parts = [int(s) for s in address.split(",")]
    index = parts[0]
    if not 0 <= index < len(doc) or len(parts) != (3 if operation == "tile" else 1):
        raise ValueError("Invalid page request")
    if operation in {"preview", "thumbnail", "tile"}:
        return raster(doc, index, operation, *parts[1:])
    if operation == "layer":
        result = page_layer(doc, index)
    elif operation == "pagetext":
        result = ["".join(value for value, _ in page_layer(doc, index)["glyphs"])]
    elif operation == "outline":
        result = outline(doc)
    elif operation == "text":
        result = document_text(doc)
    else:
        raise ValueError("Unknown viewer operation")
    return json.dumps(result, allow_nan=False, separators=(",", ":")).encode("ascii")


def serve(doc: pdfium.PdfDocument, requests: BinaryIO, responses: BinaryIO) -> None:
    while line := requests.readline(64):
        if not line.endswith(b"\n"):
            raise ValueError("Invalid viewer frame")
        try:
            operation, address = line.decode("ascii").split()
            output = view(doc, operation, address)
            if len(output) > 10 * 1024 * 1024:
                raise ValueError("Viewer result exceeds budget")
        except ValueError:
            output = b""  # A zero-length frame reports a rejected query.
        responses.write(len(output).to_bytes(4, "big"))
        responses.write(output)
        responses.flush()


def run(arguments: list[str]) -> None:
    protocol, operation, source, *options = arguments
    if protocol != "1":
        raise ValueError("Unsupported desktop protocol")
    if operation == "viewer" and not options:
        with viewer_document(Path(source)) as doc:
            enable_form_appearances(doc)
            serve(doc, sys.stdin.buffer, sys.stdout.buffer)
        return
    if operation == "inspect-info":
        from azeo_document_studio.pdf_signatures import available as signing_available
        destination, _ = options
        with viewer_document(Path(source)) as doc:
            pages = len(doc)
        processable = pages <= MAX_PAGES and Path(source).stat().st_size <= MAX_BYTES
        info = {"pages": pages, "layout": processable and layout_available(),
                "signing": processable and signing_available(),
                "ocr_languages": available_languages() if processable else [],
                "export_profiles": ["word-semantic", "word-fixed", "excel-us", "excel-de", "powerpoint"]
                if processable else []}
        Path(destination).write_text(json.dumps(info), encoding="ascii")
        return
    with Path(source).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise PdfInputError(8, "This PDF exceeds the 50 MiB input limit")
    if operation == "edit" and len(options) in (2, 3):
        destination, request, *additional = options
        with Path(request).open("rb") as stream:
            payload = stream.read(64 * 1024 + 1)
        if len(payload) > 64 * 1024:
            raise ValueError("Edit request exceeds limit")
        other = None
        if additional:
            with Path(additional[0]).open("rb") as stream:
                other = stream.read(MAX_BYTES + 1)
        edit = parse_edit(json.loads(payload))
        result = apply_edit(data, edit, other)
        if isinstance(edit, Recognize) and result is data:
            raise NoNewText("OCR found no additional text")
        Path(destination).write_bytes(result)
        return
    if operation == "compare":
        from azeo_document_studio.pdf_compare import compare
        destination, revised = options
        with Path(revised).open("rb") as stream:
            rows = compare(data, stream.read(MAX_BYTES + 1))
        Path(destination).write_text(json.dumps([asdict(row) for row in rows]), encoding="utf-8")
        return
    if operation in {"sign-copy", "verify-signatures"}:
        from azeo_document_studio.pdf_signatures import MAX_CREDENTIAL, sign_copy, verify

        def read_credential(path: str) -> bytes:
            with Path(path).open("rb") as stream:
                content = stream.read(MAX_CREDENTIAL + 1)
            if not 1 <= len(content) <= MAX_CREDENTIAL:
                raise ValueError("Credential exceeds the validation budget")
            return content

        if operation == "sign-copy":
            destination, identity = options
            password = sys.stdin.buffer.read(1025)
            if len(password) > 1024:
                raise ValueError("Passphrase exceeds the signing budget")
            output = sign_copy(data, read_credential(identity), password.decode("utf-8"))
        else:
            destination, root, crl = options
            reports = verify(data, read_credential(root) if root != "-" else None,
                             read_credential(crl) if crl != "-" else None)
            output = json.dumps([asdict(report) for report in reports]).encode("utf-8")
        Path(destination).write_bytes(output)
        return
    destination, page_number = options
    if operation == "privacy-copy":
        from azeo_document_studio.pdf_privacy import Redaction, encrypt_copy, redacted_copy
        payload=sys.stdin.buffer.read(48*1024+1)
        if len(payload)>48*1024:
            raise ValueError("Privacy request exceeds its limit")
        spec=json.loads(payload)
        if spec["kind"]=="redact":
            output=redacted_copy(data,[Redaction(r["page"],tuple(r["rect"])) for r in spec["regions"]])
        elif spec["kind"]=="encrypt":
            output=encrypt_copy(data,spec["user_password"],spec["owner_password"],spec["allow_print"],spec["allow_copy"])
        else:
            raise ValueError("Unknown privacy action")
    elif operation in {"print-pdf", "print-markdown"}:
        from azeo_document_studio.print_layout import PrintSettings, print_sheets
        if len(page_number) > 1024:
            raise ValueError("Print request exceeds its limit")
        spec = json.loads(page_number)
        output = print_sheets(data, PrintSettings(**spec), typeset=operation == "print-markdown")
    elif operation in {"import-docx", "import-xlsx", "import-pptx"}:
        from azeo_document_studio.office_import import import_office
        output = import_office(data, operation.removeprefix("import-")).text.encode("utf-8")
    elif operation in {"publish-html", "publish-epub"}:
        from azeo_document_studio.markdown_publish import publish_markdown
        output = publish_markdown(data.decode("utf-8"), operation.removeprefix("publish-"))
    elif operation == "inspect":
        output = str(len(inspect(data).pages)).encode("ascii")
    elif operation == "powerpoint":
        from azeo_document_studio.slide_export import editable_slides
        output = editable_slides(data)
    elif operation in {"excel-us", "excel-de"}:
        from azeo_document_studio.table_workbook import structured_workbook
        output = structured_workbook(extract_document(data), pdf=data, locale="en-US" if operation=="excel-us" else "de-DE")
    elif operation in {"word-semantic", "word-fixed"}:
        from azeo_document_studio.word_export import fixed_document, semantic_document
        output = fixed_document(data) if operation == "word-fixed" else semantic_document(data)
    elif operation == "catalog":
        from azeo_document_studio.pdf_layers import catalog_info
        output = json.dumps(catalog_info(data), default=asdict).encode("utf-8")
    elif operation == "fields":
        from azeo_document_studio.pdf_forms import inspect_fields
        output = json.dumps([asdict(field) for field in inspect_fields(data)]).encode()
    elif operation == "objects":
        from azeo_document_studio.pdf_objects import page_objects
        output = json.dumps([asdict(item) for item in page_objects(data, int(page_number))],allow_nan=False).encode("utf-8")
    elif operation == "render":
        output = render(data, int(page_number))
    elif operation in {"export", "export-layout"}:
        output = write_package(data, extract_document(data, include_assets=True), render, layout=operation == "export-layout")
    else:
        raise ValueError("Unknown desktop operation")
    Path(destination).write_bytes(output)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except NoNewText:
        sys.exit(6)
    except ObjectEditError:
        sys.exit(7)
    except ReadOnlyPdf:
        sys.exit(4)
    except UnsupportedCatalog:
        sys.exit(5)
    except PdfInputError as error:
        sys.exit(error.status)
    except pdfium.PdfiumError:
        sys.exit(12)
    except ValueError:
        sys.exit(2)
