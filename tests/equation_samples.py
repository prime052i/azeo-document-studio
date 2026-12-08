"""Typeset math independent of the PDF recognition adapter."""
from io import BytesIO

from PIL import Image, ImageDraw
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def equation_pages() -> bytes:
    output = BytesIO()
    canvas = Canvas(output, pagesize=(360,420), invariant=True)
    def glyph(text, x, y, size=16):
        canvas.setFont("Helvetica",size)
        canvas.drawString(x,y,text)
    glyph("E = mc",40,360)
    glyph("2",91,368,10)
    glyph("v",40,285)
    glyph("0",49,280,10)
    glyph("12",49,293,10)
    glyph("= 4",67,285)
    glyph("y =",40,210)
    glyph("7",77,217,11)
    canvas.line(72,214,88,214)
    glyph("9",77,201,11)
    glyph("= 2",62,135)
    from pathlib import Path
    import reportlab
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont("EquationFixtureVera", str(Path(reportlab.__file__).parent/"fonts/Vera.ttf")))
    canvas.setFont("EquationFixtureVera",16)
    canvas.drawString(40,135,"π")
    glyph("a = ?",40,75)
    canvas.showPage()
    with Image.new("RGB",(220,60),"white") as image:
        ImageDraw.Draw(image).line([(15,45),(23,49),(30,12),(135,12)],fill="black",width=3)
        canvas.drawImage(ImageReader(image),40,300,160,44)
    glyph("Equation 5. Original scan",40,280,12)
    canvas.showPage()
    canvas.save()
    return output.getvalue()
