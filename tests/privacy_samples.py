from io import BytesIO
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas


def privacy_sample() -> bytes:
    stream=BytesIO()
    doc=Canvas(stream,pagesize=(300,400),invariant=True,pageCompression=0)
    doc.drawString(40,350,"PUBLIC HEADER")
    doc.drawString(45,190,"PRIVATE FIXTURE")
    doc.showPage()
    doc.drawString(40,190,"SECOND PAGE");doc.save()
    writer=PdfWriter(clone_from=PdfReader(stream))
    writer.add_metadata({"/Title":"PRIVATE FIXTURE"})
    writer.add_attachment("fixture.txt",b"PRIVATE FIXTURE")
    writer.add_outline_item("PRIVATE FIXTURE",0)
    out=BytesIO();writer.write(out)
    return out.getvalue()
