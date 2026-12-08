"""Write display-safe crops derived from the same bounded PDFium page raster as the package."""
from __future__ import annotations

from collections.abc import Callable
from hashlib import sha256
from io import BytesIO, StringIO
from math import ceil, floor
import re

from PIL import Image

from .document_model import NativePage, PageAsset

MAX_CROP_PIXELS = 48_000_000
MAX_REGIONS = 512


class FigureGallery:
    def __init__(self) -> None:
        self.used_originals: set[str] = set()
        self.pages: list[dict] = []
        self.markdown = StringIO()
        self.pixels = 0
        self.regions = 0

    def add_page(self, page: NativePage, image: Image.Image, page_asset: PageAsset,
                 write: Callable[[str, bytes], None]) -> None:
        regions = []
        warnings = list(page.figure_warnings)
        by_id = {line.id: line for line in page.lines}
        width, height = image.size
        scale_x = width / page.geometry.width
        scale_y = height / page.geometry.height
        for index, region in enumerate(page.figures, 1):
            x0, y0, x1, y1 = region.bbox
            pixels = (max(0, floor(x0*scale_x)), max(0, floor(y0*scale_y)),
                      min(width, ceil(x1*scale_x)), min(height, ceil(y1*scale_y)))
            x, y, right, bottom = pixels
            full_page = pixels == (0, 0, width, height)
            area = 0 if full_page else (right-x) * (bottom-y)
            if self.regions >= MAX_REGIONS or self.pixels + area > MAX_CROP_PIXELS:
                warnings.append("Figure crop budget reached; remaining regions are preserved in the page image")
                break
            key = f"p{page.number}-figure{index}"
            if full_page:
                path, digest = page_asset.path, page_asset.sha256
            else:
                path = f"assets/figures/{key}.png"
                with image.crop(pixels) as crop, BytesIO() as out:
                    crop.save(out, format="PNG")
                    encoded = out.getvalue()
                write(path, encoded)
                digest = sha256(encoded).hexdigest()
            self.pixels += area
            self.regions += 1
            if not self.markdown.tell():
                self.markdown.write("# Figures\n\n")
            self.markdown.write(f"## Page {page.number}, figure {index}\n\n")
            start = self.markdown.tell()
            self.markdown.write(f"![Figure {index} on page {page.number}]({path})")
            end = self.markdown.tell()
            self.markdown.write("\n\n")
            if region.caption:
                # Quote punctuation in document text so captions cannot introduce active Markdown.
                self.markdown.write(re.sub(r"([^\w\s])", r"\\\1", by_id[region.caption].text) + "\n\n")
            originals = {name: page.original_images[name] for name in region.objects if name in page.original_images}
            self.used_originals.update(originals.values())
            regions.append({"original_images": originals, "id": key, "kind": region.kind, "bbox": region.bbox, "pixel_rect": pixels,
                            "source_objects": region.objects, "caption_line_id": region.caption,
                            "path": path, "sha256": digest,
                            "markdown_range": [start, end]})
        self.pages.append({"page": page.number, "page_asset": f"p{page.number}-image",
                           "figures": regions, "warnings": warnings})
