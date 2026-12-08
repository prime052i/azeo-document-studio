from io import BytesIO

from PIL import Image, ImageDraw
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from table_samples import measurement_tables


def word_pages() -> bytes:
    body = BytesIO()
    canvas = Canvas(body,pagesize=(420,500),invariant=True)
    canvas.setFillColorRGB(.15,.32,.53)
    canvas.rect(0,480,420,20,fill=1,stroke=0)
    canvas.setFillColorRGB(0,0,0)
    canvas.setFont("Helvetica-Bold",24)
    canvas.drawString(32,430,"Pressure report")
    canvas.setFont("Helvetica",12)
    canvas.drawString(32,395,"The measured pressure")
    canvas.drawString(32,380,"was -1.25 kPa.")
    canvas.drawString(32,337,"Record 0007.")
    canvas.showPage()
    canvas.setPageSize((350,230))
    with Image.new("RGB",(290,170),"#d5e2ee") as image:
        drawing = ImageDraw.Draw(image)
        drawing.rectangle((22,35,100,130), fill="#436c92")
        drawing.ellipse((135,22,238,125),fill="#b68351")
        canvas.drawImage(ImageReader(image),20,20,290,170)
    canvas.showPage()
    canvas.save()
    reader = PdfReader(body)
    writer = PdfWriter()
    writer.add_page(reader.pages[0])
    writer.add_page(PdfReader(BytesIO(measurement_tables())).pages[0])
    page = writer.add_page(reader.pages[1])
    page.cropbox = RectangleObject((10,10,330,210))
    page.rotate(90)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()
