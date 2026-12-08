from io import BytesIO
from reportlab.pdfgen.canvas import Canvas


def pages(*items):
    stream = BytesIO()
    pdf = Canvas(stream, pagesize=(200, 280), invariant=True)
    for label, red in items:
        pdf.drawString(20, 200, label)
        if red:
            pdf.setFillColorRGB(1, 0, 0)
            pdf.rect(40, 50, 30, 25, fill=True)
        pdf.showPage()
    pdf.save()
    return stream.getvalue()
