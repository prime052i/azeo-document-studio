"""Render a bounded PDF page using the shared local PDFium adapter."""
from contextlib import closing
from io import BytesIO
from math import ceil, isfinite
from threading import Lock

import pypdfium2 as pdfium

MAX_PIXELS = 12_000_000

# PDFium is process-wide and its native calls must be serialized across API threads.
_PDFIUM_LOCK = Lock()


def render(data: bytes, index: int, scale: float = 1.5) -> bytes:
    if not 0.25 <= scale <= 2:
        raise ValueError("Scale out of range")
    with _PDFIUM_LOCK, closing(pdfium.PdfDocument(data)) as doc:
        if not 0 <= index < len(doc):
            raise ValueError("Invalid page")
        with closing(doc[index]) as page:
            width, height = page.get_size()
            if not all(isfinite(v) and v > 0 for v in (width, height)):
                raise ValueError("Invalid render dimensions")
            if ceil(width * scale) * ceil(height * scale) > MAX_PIXELS:
                raise ValueError("Page exceeds pixel budget")
            with closing(page.render(scale=scale)) as bitmap:
                image = bitmap.to_pil().copy()
    with image, BytesIO() as output:
        image.save(output, format="PNG")
        return output.getvalue()
