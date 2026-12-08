"""Compose passive PDF print sheets with a shared, one-based page-range contract."""
from dataclasses import dataclass
from io import BytesIO
from math import ceil
import re

from PIL import Image
from pypdf import PdfWriter, Transformation
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from .document_model import PageGeometry
from .native_pdf import inspect
from .pdf_renderer import render

PAPERS = {"letter": LETTER, "a4": A4}


@dataclass(frozen=True)
class PrintSettings:
    paper: str = "letter"
    layout: str = "single"
    pages: str = ""

    def __post_init__(self) -> None:
        if self.paper not in PAPERS or self.layout not in {"single", "two-up", "booklet"}:
            raise ValueError("Choose Letter or A4 and a supported print layout")
        if not isinstance(self.pages, str) or len(self.pages) > 400:
            raise ValueError("Page range exceeds its limit")

    @property
    def sheet_size(self) -> tuple[float, float]:
        w, h = PAPERS[self.paper]
        return (w, h) if self.layout == "single" else (h, w)

    def sheets(self, count: int) -> list[tuple[int | None, ...]]:
        if not 1 <= count <= 100:
            raise ValueError("Print jobs support 1–100 logical pages")
        selection: list[int | None] = []
        for part in (self.pages.strip() or f"1-{count}").split(","):
            match = re.fullmatch(r"\s*([0-9]{1,3})(?:\s*-\s*([0-9]{1,3}))?\s*", part)
            if not match:
                raise ValueError("Use one-based pages or ranges such as 1-3,5")
            first, last = int(match[1]), int(match[2] or match[1])
            if not 1 <= first <= last <= count:
                raise ValueError("Page range falls outside the document or runs backwards")
            for number in range(first, last + 1):
                if number in selection:
                    raise ValueError("A page occurs more than once in the print range")
                selection.append(number)
        if self.layout == "single":
            return [(page,) for page in selection]
        if self.layout == "two-up":
            if len(selection) % 2:
                selection.append(None)
            return list(zip(selection[::2], selection[1::2]))
        selection.extend([None] * (-len(selection) % 4))
        sides = []
        for i in range(0, len(selection)//2, 2):
            sides.extend([(selection[-i-1], selection[i]), (selection[i+1], selection[-i-2])])
        return sides


def placement(sheet: tuple[float, float], slots: int, position: int,
              width: float, height: float) -> tuple[float, float, float]:
    """Fit to a 1/4-inch inset on each slot, centered in both directions."""
    slot_width = sheet[0] / slots
    scale = min((slot_width - 36) / width, (sheet[1] - 36) / height)
    return (position * slot_width + (slot_width - width * scale) / 2,
            (sheet[1] - height * scale) / 2, scale)


def print_sheets(data: bytes, settings: PrintSettings, *, typeset: bool = False) -> bytes:
    if typeset:
        from .print_markdown import typeset_markdown
        data = typeset_markdown(data.decode("utf-8"), PAPERS[settings.paper])
    reader = inspect(data)
    if "/AcroForm" in reader.root_object:
        raise ValueError("Interactive form appearances are unsupported in print copies")
    sheets = settings.sheets(len(reader.pages))
    output = BytesIO()
    sheet_size = settings.sheet_size
    pixels = encoded = 0
    if typeset:
        # Only locally generated page streams enter this vector merge.
        writer = PdfWriter()
    else:
        canvas = Canvas(output, pagesize=sheet_size, invariant=True, pageCompression=1)
        canvas.setTitle("Print sheets")
    for side in sheets:
        if typeset:
            page_out = writer.add_blank_page(*sheet_size)
        for slot, number in enumerate(side):
            if number is None:
                continue
            page = reader.pages[number - 1]
            geom = PageGeometry.from_pdf(tuple(map(float, page.mediabox)), tuple(map(float, page.cropbox)),
                                         page.rotation, float(page.user_unit))
            x, y, scale = placement(sheet_size, len(side), slot, geom.width, geom.height)
            if typeset:
                page_out.merge_transformed_page(page, Transformation().scale(scale).translate(x, y))
                continue
            pixels += ceil(2 * geom.width/geom.user_unit) * ceil(2 * geom.height/geom.user_unit)
            if pixels > 140_000_000:
                raise ValueError("Print job exceeds the rendered pixel budget")
            image = render(data, number - 1, 2)
            encoded += len(image)
            if encoded > 64 * 1024 * 1024:
                raise ValueError("Print job exceeds the image budget")
            with Image.open(BytesIO(image)) as bitmap:
                canvas.drawImage(ImageReader(bitmap), x, y, width=geom.width*scale, height=geom.height*scale)
        if not typeset:
            canvas.showPage()
    if typeset:
        writer.write(output)
    else:
        canvas.save()
    if output.tell() > 96 * 1024 * 1024:
        raise ValueError("Print job exceeds the output budget")
    return output.getvalue()
