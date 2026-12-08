from io import BytesIO
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def object_pages() -> bytes:
    stream = BytesIO()
    pdf = Canvas(stream, pagesize=(300,400),invariant=True)
    image = ImageReader(Image.new("RGB",(40,30),(40,110,164)))
    for page in range(2):
        pdf.setFont("Helvetica",18)
        pdf.drawString(30,360,"CHANNEL 08")
        pdf.drawString(30,310,"CHANNEL 08")
        pdf.drawImage(image,20,40,60,60)
        pdf.drawImage(image,150,40,60,60)
        pdf.saveState()
        path = pdf.beginPath()
        path.rect(0,0,35,35)
        pdf.clipPath(path,stroke=0)
        pdf.drawString(5,18,"Clipped label")
        pdf.restoreState()
        pdf.showPage()
    pdf.save()
    return stream.getvalue()
