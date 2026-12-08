from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw


def slide_pages() -> bytes:
    stream=BytesIO()
    c=Canvas(stream,pagesize=(720,405),invariant=True)
    c.setFillColorRGB(.12,.25,.4)
    c.rect(0,337,720,68,stroke=0,fill=1)
    c.setFillColorRGB(1,1,1)
    c.setFont("Helvetica-Bold",28)
    c.drawString(34,360,"Calibration report")
    c.setFillColorRGB(.85,.55,.2)
    c.rect(35,95,165,145,stroke=0,fill=1)
    c.setStrokeColorRGB(.11,.26,.4)
    c.setLineWidth(3)
    c.line(235,120,310,205)
    c.setFont("Helvetica",18)
    c.setFillColorRGB(.12,.25,.4)
    c.drawString(340,180,"Gain -0.82")
    c.showPage()
    c.setPageSize((360,360))
    with Image.new("RGB",(100,100),"#b7d4cc") as image:
        ImageDraw.Draw(image).ellipse((25,25,75,75),fill="#225544")
        c.drawImage(ImageReader(image),30,30,300,300)
    c.showPage()
    c.save()
    return stream.getvalue()
