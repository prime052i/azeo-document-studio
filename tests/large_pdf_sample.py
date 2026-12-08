"""Generated text pages and an optional uncompressed attachment for viewer qualification."""
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas


def write_large_pdf(path: Path, pages: int = 1020, attachment_mib: int = 0) -> None:
    stream = BytesIO()
    canvas = Canvas(stream, pagesize=(400, 540), invariant=True)
    for number in range(1, pages + 1):
        canvas.drawString(40, 480, f"Reader qualification page {number}")
        canvas.showPage()
    canvas.save()
    if attachment_mib:
        writer = PdfWriter(clone_from=PdfReader(BytesIO(stream.getvalue())))
        writer.add_attachment("size-fixture.bin", b"x" * (attachment_mib * 1024 * 1024))
        writer.write(path)
    else:
        path.write_bytes(stream.getvalue())
