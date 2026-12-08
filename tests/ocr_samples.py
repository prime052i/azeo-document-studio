"""Locally authored scan fixtures with ground truth, generated without network access."""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import reportlab
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

LABELS = {"eng": "October balance: -42.75", "fra": "École française: déjà payé", "deu": "Grüne Bäume im März"}
FONT = Path(reportlab.__file__).parent / "fonts/Vera.ttf"


def scan(label: str, *, native: str | None = None, degraded: bool = False) -> bytes:
    out = BytesIO()
    canvas = Canvas(out, pagesize=(410, 150), invariant=True)
    with Image.new("RGB", (1500, 210), "white") as image:
        ImageDraw.Draw(image).text((45, 45), label, font=ImageFont.truetype(str(FONT), 70), fill="black")
        if degraded:
            with image.resize((480, 67), Image.Resampling.LANCZOS) as reduced:
                with reduced.rotate(1.5, resample=Image.Resampling.BICUBIC, fillcolor="white") as skewed:
                    canvas.drawImage(ImageReader(skewed), 20, 45, width=365, height=51)
        else:
            canvas.drawImage(ImageReader(image), 20, 45, width=365, height=51)
    if native:
        canvas.drawString(30, 120, native)
    canvas.bookmarkPage("first")
    canvas.addOutlineEntry("Test scan", "first")
    canvas.linkURL("https://example.com/", (25,10,110,24), relative=0)
    canvas.save()
    return out.getvalue()
