from io import BytesIO
from reportlab.pdfgen.canvas import Canvas

COLORS = ((202,51,61),(47,134,88),(66,98,186),(220,150,61),(130,78,161))


def print_pages() -> bytes:
    stream = BytesIO()
    page = Canvas(stream, pagesize=(190,260), invariant=True)
    for index, rgb in enumerate(COLORS, 1):
        page.setFillColorRGB(*(v/255 for v in rgb))
        page.rect(0,0,190,260,fill=1,stroke=0)
        page.setFillColorRGB(1,1,1)
        page.drawString(12,235,f"Page {index}")
        page.showPage()
    page.save()
    return stream.getvalue()
