"""Adapt pypdf page dictionaries and pdfplumber native content to the shared model."""
from hashlib import sha256
from io import BytesIO
from math import isfinite
from typing import Callable

import pdfplumber
from pdfplumber.page import Page
from pdfplumber.utils.exceptions import MalformedPDFException, PdfminerException
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from pypdf.generic import RectangleObject

from . import attachment_metadata, equations, figure_regions, table_grid
from .source_images import SourceImages
from .document_model import Box, NativeDocument, NativeLine, NativePage, NativeTable, PageGeometry

MAX_BYTES = 50 * 1024 * 1024
MAX_PAGES = 100
MAX_GLYPHS = 500_000
MAX_TABLE_CELLS = 100_000


class PdfInputError(ValueError):
    """An input rejection with a stable, content-free worker status."""
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def inspect(data: bytes) -> PdfReader:
    if len(data) > MAX_BYTES:
        raise PdfInputError(8, "This PDF exceeds the 50 MiB input limit")
    if not data.startswith(b"%PDF-"):
        raise PdfInputError(9, "The selected file has no PDF header")
    try:
        reader = PdfReader(BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise PdfInputError(3, "Encrypted PDFs are not supported in this release")
        if not 1 <= len(reader.pages) <= MAX_PAGES:
            raise PdfInputError(10, "This operation supports PDFs containing 1–100 pages")
    except (PdfReadError, KeyError, RecursionError) as exc:
        raise PdfInputError(11, "Could not read the PDF page tree") from exc
    return reader


def _pdf_box(rectangle: RectangleObject) -> Box:
    return (float(rectangle.left), float(rectangle.bottom),
            float(rectangle.right), float(rectangle.top))


def page_box_mapper(page: Page, geometry: PageGeometry) -> Callable[[Box], Box]:
    number = page.page_number
    # pdfplumber uses rotated media coordinates, anchored at its own media origin.
    media_left, media_top, _, _ = geometry.pdf_to_page.box(geometry.media_box)
    unit = geometry.user_unit

    def page_box(bounds: Box) -> Box:
        x0, y0, x1, y1 = bounds
        left, top = page.mediabox[:2]
        box = (media_left + (x0 - left) * unit, media_top + (y0 - top) * unit,
               media_left + (x1 - left) * unit, media_top + (y1 - top) * unit)
        if not all(map(isfinite, box)):
            raise ValueError(f"Invalid native bounds on page {number}")
        return box

    return page_box


def _read_page(page: Page, geometry: PageGeometry, cells_remaining: int,
               sources: SourceImages | None, include_equations: bool = False) -> tuple[NativePage, int]:
    number = page.page_number
    page_box = page_box_mapper(page, geometry)
    text = page.extract_text()
    lines = []
    cursor = 0
    for item in page.extract_text_lines(strip=False, return_chars=False):
        value = item["text"]
        start = text.find(value, cursor)
        if start < 0 or text[cursor:start].strip():
            raise ValueError(f"Cannot map native text on page {number}")
        cursor = start + len(value)
        box = page_box((item["x0"], item["top"], item["x1"], item["bottom"]))
        lines.append(NativeLine(f"p{number}-line{len(lines)+1}", box, value, start))
    if text[cursor:].strip():
        raise ValueError(f"Incomplete native text mapping on page {number}")

    tables = []
    for index, table in enumerate(page.find_tables(), 1):
        # pdfplumber expands sparse detections to a rectangular grid.
        columns = len({cell[0] for cell in table.cells})
        rows = len({cell[1] for cell in table.cells})
        cells_remaining -= rows * columns
        if cells_remaining < 0:
            raise ValueError("PDF exceeds the detected table cell budget")
        values = [[cell or "" for cell in row] for row in table.extract()]
        tables.append(NativeTable(f"p{number}-table{index}", page_box(table.bbox), values,
                                  table_grid.reconstruct(table, values, page_box)))
    result = NativePage(number, geometry, text, lines, tables, len(page.images))
    if include_equations:
        result.equations, result.equation_warnings = equations.collect(page, geometry, page_box, lines, tables)
    if sources is not None:
        result.figures, result.figure_warnings = figure_regions.collect(page, geometry, lines, tables, page_box)
        used = {obj for figure in result.figures for obj in figure.objects}
        for index, image in enumerate(page.images[:figure_regions.MAX_IMAGES], 1):
            key = f"image-{index}"
            if key in used and (digest := sources.record(image)):
                result.original_images[key] = digest
    return result, cells_remaining


def extract_document(data: bytes, *, include_assets: bool = False, include_equations: bool = False) -> NativeDocument:
    reader = inspect(data)
    sources = SourceImages() if include_assets else None
    pages = []
    glyphs_remaining = MAX_GLYPHS
    cells_remaining = MAX_TABLE_CELLS
    try:
        with pdfplumber.open(BytesIO(data)) as pdf:
            if len(pdf.pages) != len(reader.pages):
                raise ValueError("PDF parsers disagree on page count")
            for raw, page in zip(reader.pages, pdf.pages):
                geometry = PageGeometry.from_pdf(_pdf_box(raw.mediabox), _pdf_box(raw.cropbox),
                                                 raw.rotation, float(raw.user_unit))
                glyphs_remaining -= len(page.chars)
                if glyphs_remaining < 0:
                    raise ValueError("PDF exceeds the native glyph budget")
                result, cells_remaining = _read_page(page, geometry, cells_remaining, sources,
                                                     include_equations or include_assets)
                pages.append(result)
                page.close()
    except (MalformedPDFException, PdfminerException) as exc:
        raise ValueError("Could not extract native PDF content") from exc
    doc = NativeDocument(sha256(data).hexdigest(), pages, image_sources=sources)
    if include_assets:
        try:
            doc.attachments = attachment_metadata.collect(reader)
        except (ValueError, PdfReadError):
            # Keep document export usable and disclose incomplete metadata in the catalog.
            doc.attachments = []
            doc.attachment_warnings.append("Attachment metadata unavailable; the source PDF retains the original entries")
    return doc
