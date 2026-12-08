"""Local viewer queries in the rotated, cropped coordinate space used by PDFium."""
from contextlib import closing
from math import ceil, isfinite
from typing import TypedDict

import pypdfium2 as pdfium
from pypdfium2 import raw

from .document_model import Box, PageGeometry
from .native_pdf import MAX_GLYPHS, MAX_PAGES
from .pdf_renderer import encode_page

MAX_PAGE_GLYPHS = 50_000
TILE = 768
MAX_TILE_AXIS = 64


class PageLayer(TypedDict):
    width: float
    height: float
    glyphs: list[tuple[str, Box | None]]


class Bookmark(TypedDict):
    title: str
    level: int
    page: int | None


def _layer(page: pdfium.PdfPage, remaining: int) -> tuple[PageLayer, int]:
    crop = page.get_bbox()
    geometry = PageGeometry.from_pdf(crop, crop, page.get_rotation(), 1)
    glyphs: list[tuple[str, Box | None]] = []
    with closing(page.get_textpage()) as text:
        count = text.count_chars()
        if count > min(MAX_PAGE_GLYPHS, remaining):
            raise ValueError("Viewer text exceeds the glyph budget")
        for i in range(count):
            code = raw.FPDFText_GetUnicode(text, i)
            if not code or code > 0x10ffff or 0xd800 <= code <= 0xdfff:
                continue
            value = chr(code)
            if value == "\r":
                continue
            if value == "\n":
                if glyphs and glyphs[-1][0] != "\n":
                    glyphs.append((value, None))
                continue
            if code < 32:
                continue
            bounds = text.get_charbox(i, loose=value.isspace())
            if not all(map(isfinite, bounds)):
                raise ValueError("Invalid glyph bounds")
            left, top, right, bottom = geometry.pdf_to_page.box(bounds)
            box = (max(0., left), max(0., top), min(right, geometry.width), min(bottom, geometry.height))
            if box[0] < box[2] and box[1] < box[3]:
                glyphs.append((value, box))
            elif value.isspace() and 0 <= left <= geometry.width and 0 <= top <= geometry.height:
                glyphs.append((value, None))
        if glyphs and glyphs[-1][0] == "\n":
            glyphs.pop()
    return {"width": geometry.width, "height": geometry.height, "glyphs": glyphs}, count


def page_layer(doc: pdfium.PdfDocument, index: int) -> PageLayer:
    with closing(doc[index]) as page:
        return _layer(page, MAX_PAGE_GLYPHS)[0]


def document_text(doc: pdfium.PdfDocument) -> list[str]:
    if len(doc) > MAX_PAGES:
        raise ValueError("Too many pages")
    pages = []
    remaining = MAX_GLYPHS
    for i in range(len(doc)):
        with closing(doc[i]) as page:
            layer, count = _layer(page, remaining)
            pages.append("".join(value for value, _ in layer["glyphs"]))
            remaining -= count
    return pages


def outline(doc: pdfium.PdfDocument) -> list[Bookmark]:
    result: list[Bookmark] = []
    for bookmark in doc.get_toc(max_depth=64):
        if len(result) >= 4096:
            raise ValueError("Outline exceeds viewer limit")
        # The supported 4.x provider exposes a named tuple, 5.x a bookmark handle.
        if hasattr(bookmark, "get_dest"):
            dest = bookmark.get_dest()
            page = dest.get_index() if dest else None
            title = bookmark.get_title()
        else:
            page = bookmark.page_index
            title = bookmark.title
        if len(title) > 4096:
            raise ValueError("Outline title exceeds viewer limit")
        result.append({"title": title, "level": bookmark.level,
                       "page": page if page is not None and 0 <= page < len(doc) else None})
    return result


def raster(doc: pdfium.PdfDocument, index: int, mode: str, column: int = 0, row: int = 0) -> bytes:
    with closing(doc[index]) as page:
        width, height = page.get_size()
        if not all(isfinite(v) and 0 < v <= 10_000_000 for v in (width, height)):
            raise ValueError("Invalid page size")
        if mode in {"thumbnail", "preview"}:
            scale = min(1.5, (128 if mode == "thumbnail" else 1440) / max(width, height))
            return encode_page(page, scale)
        if mode != "tile" or not 0 <= column < MAX_TILE_AXIS or not 0 <= row < MAX_TILE_AXIS:
            raise ValueError("Invalid tile")
        # Two pixels per canvas unit makes all four crop offsets exact half-integers.
        w, h = ceil(width * 2), ceil(height * 2)
        if max(w, h) > MAX_TILE_AXIS * TILE:
            raise ValueError("Page exceeds detail zoom limit")
        x, y = column * TILE, row * TILE
        if x >= w or y >= h:
            raise ValueError("Tile outside page")
        crop = (x / 2, max(0, h - y - TILE) / 2, max(0, w - x - TILE) / 2, y / 2)
        return encode_page(page, 2, crop)
