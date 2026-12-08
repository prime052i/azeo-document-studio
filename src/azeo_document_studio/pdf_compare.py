"""Align PDF revisions using native text and bounded, rendered page previews."""
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from difflib import SequenceMatcher
from hashlib import sha256
from math import isfinite

import pypdfium2 as pdfium
from PIL import Image, ImageChops

from .native_pdf import MAX_GLYPHS, inspect
from .pdf_renderer import _PDFIUM_LOCK, enable_form_appearances
from .pdf_viewer import MAX_PAGE_GLYPHS

PREVIEW_EDGE = 384


@dataclass(frozen=True)
class PageSample:
    text: str
    size: tuple[float, float]
    raster_size: tuple[int, int]
    pixels: bytes

    def key(self) -> tuple[str, tuple[float, float], bytes]:
        return self.text, self.size, sha256(self.pixels).digest()


def samples(pdf: bytes) -> list[PageSample]:
    inspect(pdf)
    result = []
    remaining = MAX_GLYPHS
    with _PDFIUM_LOCK, closing(pdfium.PdfDocument(pdf)) as doc:
        enable_form_appearances(doc)
        for number in range(len(doc)):
            with closing(doc[number]) as page, closing(page.get_textpage()) as text:
                count = text.count_chars()
                if not 0 <= count <= min(remaining, MAX_PAGE_GLYPHS):
                    raise ValueError("Comparison exceeds the document text budget")
                remaining -= count
                size = page.get_size()
                if not all(isfinite(n) and 0 < n <= 10_000_000 for n in size):
                    raise ValueError("Unsupported page dimensions")
                with closing(page.render(scale=PREVIEW_EDGE / max(size), draw_annots=True)) as bitmap:
                    with bitmap.to_pil() as original, original.convert("RGB") as rgb:
                        result.append(PageSample(text.get_text_bounded(), size, rgb.size, rgb.tobytes()))
    return result


@dataclass(frozen=True)
class PageChange:
    before: int | None
    after: int | None
    status: str
    text_changed: bool | None = None
    visual_changed: bool | None = None
    size_changed: bool | None = None
    # Pixel rectangle in the after-page preview, exclusive right/bottom.
    pixel_bounds: tuple[int, int, int, int] | None = None
    preview_size: tuple[int, int] | None = None


def _pair(left: PageSample, right: PageSample, i: int, j: int) -> PageChange:
    bounds = None
    visual = left.raster_size != right.raster_size or left.pixels != right.pixels
    if visual and left.raster_size == right.raster_size:
        with Image.frombytes("RGB", left.raster_size, left.pixels) as a, Image.frombytes("RGB", right.raster_size, right.pixels) as b:
            with ImageChops.difference(a, b) as delta:
                bounds = delta.getbbox()
    text = left.text != right.text
    size = left.size != right.size
    return PageChange(i+1, j+1, "changed" if visual or text or size else "unchanged",
                      text, visual, size, bounds, right.raster_size)


def compare(before: bytes, after: bytes) -> list[PageChange]:
    left, right = samples(before), samples(after)
    a, b = [page.key() for page in left], [page.key() for page in right]
    result = []
    # Repeated pages cannot independently identify their originating occurrence.
    counts_a, counts_b = Counter(a), Counter(b)
    matcher = SequenceMatcher(None, a, b, autojunk=False)
    for code, i, end_i, j, end_j in matcher.get_opcodes():
        if code == "equal":
            for x, y in zip(range(i, end_i), range(j, end_j)):
                if counts_a[a[x]] != counts_b[b[y]]:
                    result.append(PageChange(x+1, y+1, "ambiguous repeat"))
                else:
                    result.append(_pair(left[x], right[y], x, y))
        elif code == "replace" and end_i - i == end_j - j == 1:
            result.append(_pair(left[i], right[j], i, j))
        else:
            result.extend(PageChange(x+1, None, "removed" if code == "delete" else "unpaired before")
                          for x in range(i, end_i))
            result.extend(PageChange(None, y+1, "added" if code == "insert" else "unpaired after")
                          for y in range(j, end_j))
    return result
