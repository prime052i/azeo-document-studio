"""Private, one-operation desktop adapter. All paths are allocated by the Rust host."""
from pathlib import Path
import sys

from azeo_document_studio.markdown_package import write_package
from azeo_document_studio.native_pdf import MAX_BYTES, extract_document, inspect
from azeo_document_studio.pdf_renderer import render


def run(arguments: list[str]) -> None:
    protocol, operation, source, destination, page_number = arguments
    if protocol != "1":
        raise ValueError("Unsupported desktop protocol")
    with Path(source).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("PDF exceeds 50 MiB")
    if operation == "inspect":
        output = str(len(inspect(data).pages)).encode("ascii")
    elif operation == "render":
        output = render(data, int(page_number))
    elif operation == "export":
        output = write_package(data, extract_document(data), render)
    else:
        raise ValueError("Unknown desktop operation")
    Path(destination).write_bytes(output)


if __name__ == "__main__":
    try:
        run(sys.argv[1:])
    except ValueError as error:
        # Only expose known application errors. Parser details may contain user text.
        if str(error) == "Encrypted PDFs are not supported in this release":
            sys.exit(3)
        sys.exit(2)
