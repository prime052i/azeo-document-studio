"""Optional, local Docling Parse adapter for positioned native words. No learned models."""
from io import BytesIO
from importlib.metadata import PackageNotFoundError, version
from math import isclose, isfinite
from typing import TYPE_CHECKING
from unicodedata import bidirectional

from .document_model import NativeDocument, NativePage
from .native_pdf import MAX_GLYPHS
from .native_layout import PageOrder, Run, order_words, render_projection, source_order

if TYPE_CHECKING:
    from docling_core.types.doc.page import SegmentedPdfPage

PARSER_VERSION = "7.28.0"
CORE_VERSION = "2.110.0"
MAX_WORDS = 100_000
MAX_PAGE_WORDS = 20_000


def available() -> bool:
    try:
        return version("docling-parse") == PARSER_VERSION and version("docling-core") == CORE_VERSION
    except PackageNotFoundError:
        return False


def _order(page: NativePage, segment: "SegmentedPdfPage") -> tuple[PageOrder, list[Run]]:
    unit = page.geometry.user_unit
    if not (isclose(segment.dimension.width * unit, page.geometry.width, abs_tol=0.05)
            and isclose(segment.dimension.height * unit, page.geometry.height, abs_tol=0.05)):
        return source_order(page, "Parsers disagree on the visible page geometry"), []
    words = []
    for index, word in enumerate(segment.word_cells):
        rect = word.rect
        if word.rendering_mode.value >= 3 or word.widget:
            return source_order(page, "Special text rendering or form fields require visual review"), []
        if any(bidirectional(char) in {"R", "AL", "RLE", "RLO", "RLI"} for char in word.text):
            return source_order(page, "Bidirectional text requires review"), []
        if (word.text_direction != "left_to_right" or rect.coord_origin != "BOTTOMLEFT"
                or abs(rect.r_y1 - rect.r_y0) > 0.05 or rect.r_x1 <= rect.r_x0):
            return source_order(page, "Rotated or bidirectional text needs review"), []
        box = rect.to_bounding_box().to_top_left_origin(page_height=segment.dimension.height)
        bounds = (box.l * unit, box.t * unit, box.r * unit, box.b * unit)
        if not all(map(isfinite, bounds)) or bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
            return source_order(page, "Invalid native word geometry"), []
        if word.text.strip():
            words.append(Run(word.text, bounds, (f"p{page.number}-word{index+1}",)))
    return order_words(page, words), words


def project(data: bytes, native: NativeDocument) -> tuple[str, dict]:
    if not available():
        raise ValueError("Install this version of Azeo with the layout extra to use the Docling profile")
    from docling_parse.pdf_parser import ContentConfig, ContentLevel, DecodeConfig, DoclingPdfParser

    config = ContentConfig(char_cells_content_level=ContentLevel.SKIP,
                           word_cells_content_level=ContentLevel.COMPUTE_AND_MATERIALIZE,
                           line_cells_content_level=ContentLevel.SKIP,
                           shapes_content_level=ContentLevel.SKIP,
                           bitmaps_content_level=ContentLevel.SKIP, include_bitmap_bytes=False)
    parser = DoclingPdfParser(loglevel="fatal")
    from docling_parse.pdf_errors import PdfLoadError
    try:
        doc = parser.load(BytesIO(data), decode_config=DecodeConfig(do_remove_duplicate_cells=False),
                          content_config=config)
    except PdfLoadError as exc:
        raise ValueError("Docling could not open the selected PDF") from exc
    pages = []
    word_records = []
    remaining = MAX_WORDS
    remaining_chars = MAX_GLYPHS
    try:
        if doc.number_of_pages() != len(native.pages):
            raise ValueError("Docling and the native adapter disagree on the page count")
        for page in native.pages:
            segment = doc.get_page(page.number)
            count = len(segment.word_cells)
            remaining -= count
            remaining_chars -= sum(len(word.text) for word in segment.word_cells)
            if count > MAX_PAGE_WORDS or min(remaining, remaining_chars) < 0:
                raise ValueError("Docling layout exceeds the native word budget")
            order, words = _order(page, segment)
            pages.append(order)
            word_records.append([{"id": w.source_ids[0], "text": w.text, "bbox": w.bbox} for w in words])
            doc.unload_pages((page.number, page.number + 1))
    except RuntimeError as exc:
        raise ValueError("Docling could not decode the selected page content") from exc
    finally:
        doc.unload()
    text, records = render_projection(pages)
    for record, words in zip(records, word_records, strict=True):
        record["words"] = words
    return text, {"schema_version": "1.0.0", "source_sha256": native.source_sha256,
                  "engine": {"name": "docling-parse", "version": PARSER_VERSION,
                             "core_version": CORE_VERSION}, "markdown_path": "reading-order.md",
                  "markdown_range_unit": "unicode_code_point", "coordinate_space": "rotated_crop_top_left_pt",
                  "pages": records}
