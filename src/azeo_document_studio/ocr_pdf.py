"""Add positioned, invisible OCR to a cloned PDF using local Tesseract models."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from math import ceil, floor, isfinite
from typing import Callable

import pdfplumber
import pypdfium2 as pdfium
from PIL import Image, ImageDraw
from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject, FloatObject,
                           NameObject, RectangleObject)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

from .document_model import Box, PageGeometry
from .native_pdf import MAX_GLYPHS, page_box_mapper
from .ocr_models import DIGESTS, require_language
from .pdf_renderer import MAX_PIXELS, _PDFIUM_LOCK

DPI = 300
MAX_TOTAL_PIXELS = 120_000_000
MAX_WORDS = 50_000


@dataclass(frozen=True)
class OcrWord:
    text: str
    bounds: Box  # Display crop in physical points, top-left origin.
    confidence: float


@dataclass(frozen=True)
class SearchableCopy:
    pdf: bytes
    words: list[list[OcrWord]]


def _pixel_box(box: Box, width: int, height: int, geometry: PageGeometry, pad: int = 0) -> tuple[int, int, int, int] | None:
    sx, sy = width / geometry.width, height / geometry.height
    x0, y0, x1, y1 = box
    rect = (max(0, floor(x0 * sx) - pad), max(0, floor(y0 * sy) - pad),
            min(width, ceil(x1 * sx) + pad), min(height, ceil(y1 * sy) + pad))
    return rect if rect[0] < rect[2] and rect[1] < rect[3] else None


def _object_box(item: dict, mapper: Callable[[Box], Box]) -> Box:
    return mapper((item["x0"], item["top"], item["x1"], item["bottom"]))


def _mask(image: Image.Image, page: pdfplumber.page.Page, geometry: PageGeometry) -> None:
    # On hybrid pages keep the union of image regions, then clear text already
    # represented by PDF glyphs, including existing invisible OCR layers.
    mapper = page_box_mapper(page, geometry)
    with Image.new("1", image.size, 0) as mask:
        draw = ImageDraw.Draw(mask)
        for item in page.images:
            rect = _pixel_box(_object_box(item, mapper), *image.size, geometry)
            if rect:
                draw.rectangle((rect[0], rect[1], rect[2]-1, rect[3]-1), fill=1)
        for word in page.extract_words():
            rect = _pixel_box(_object_box(word, mapper), *image.size, geometry, pad=3)
            if rect:
                draw.rectangle(rect, fill=0)
        with mask.point(lambda bit: 0 if bit else 255) as excluded:
            image.paste(255, mask=excluded)


def _words(api, image: Image.Image, geometry: PageGeometry, remaining: int) -> list[OcrWord]:
    from tesserocr import RIL
    api.SetImage(image)
    api.SetSourceResolution(DPI)
    api.Recognize()
    words = []
    if api.GetUTF8Text().strip():
        iterator = api.GetIterator()
        while True:
            value = iterator.GetUTF8Text(RIL.WORD).strip()
            bounds = iterator.BoundingBox(RIL.WORD)
            if value and bounds:
                if len(words) >= remaining or len(value) > 256:
                    raise ValueError("OCR text exceeds the word budget")
                x0, y0, x1, y1 = bounds
                sx, sy = geometry.width / image.width, geometry.height / image.height
                words.append(OcrWord(value, (x0*sx, y0*sy, x1*sx, y1*sy), iterator.Confidence(RIL.WORD)))
            if not iterator.Next(RIL.WORD):
                break
    return words


def _prepend_text(writer: PdfWriter, page: PageObject, geometry: PageGeometry, words: list[OcrWord],
                  page_number: int, provenance: dict[str, str]) -> None:
    # An isolated Form painted before the existing streams preserves their
    # graphics state, resource names, annotations and catalog references.
    stream = BytesIO()
    canvas = Canvas(stream, pagesize=(geometry.width, geometry.height), invariant=True)
    face = "Helvetica"
    ascent, descent = pdfmetrics.getAscentDescent(face, 1)
    for word in words:
        try:
            word.text.encode("cp1252")
        except UnicodeEncodeError as exc:
            raise ValueError("The OCR layer contains a character outside the supported Latin font") from exc
        x0, y0, x1, y1 = word.bounds
        size = (y1-y0) / (ascent-descent)
        width = pdfmetrics.stringWidth(word.text, face, size)
        if size <= 0 or width <= 0:
            raise ValueError("Invalid OCR word geometry")
        line = canvas.beginText(x0, geometry.height-y1-descent*size)
        line.setTextRenderMode(3)
        line.setFont(face, size)
        line.setHorizScale(100*(x1-x0)/width)
        line.textOut(word.text)
        canvas.drawText(line)
    canvas.save()
    overlay = PdfReader(stream).pages[0]
    form = DecodedStreamObject()
    form.set_data(overlay.get_contents().get_data())
    inverse = geometry.pdf_to_page.pdf_point
    e, f = inverse(0, geometry.height)
    u, v = inverse(1, geometry.height)
    x, y = inverse(0, geometry.height-1)
    form.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"),
                 NameObject("/BBox"): RectangleObject((0, 0, geometry.width, geometry.height)),
                 NameObject("/Matrix"): ArrayObject(FloatObject(n) for n in (u-e, v-f, x-e, y-f, e, f)),
                 NameObject("/Resources"): overlay["/Resources"].clone(writer)})
    evidence = DecodedStreamObject()
    evidence.set_data(json.dumps({**provenance, "page": page_number, "coordinates": "display-top-left-points",
                                  "words": [{"text": w.text, "bounds": w.bounds, "confidence": w.confidence}
                                            for w in words]}, allow_nan=False, separators=(",", ":")).encode("utf-8"))
    form[NameObject("/AzeoOCREvidence")] = writer._add_object(evidence.flate_encode())
    resources = DictionaryObject(page.get("/Resources", DictionaryObject()).get_object())
    objects = DictionaryObject(resources.get("/XObject", DictionaryObject()).get_object())
    name = "/AzeoOCR"
    while name in objects:
        name += "_"
    objects[NameObject(name)] = writer._add_object(form)
    resources[NameObject("/XObject")] = objects
    page[NameObject("/Resources")] = resources
    invoke = DecodedStreamObject()
    invoke.set_data(f"q {name} Do Q\n".encode("ascii"))
    contents = ArrayObject([writer._add_object(invoke)])
    if "/Contents" in page:
        previous = page["/Contents"]
        contents.extend(previous if isinstance(previous, ArrayObject) else [page.raw_get("/Contents")])
    page[NameObject("/Contents")] = contents


@contextmanager
def _renderer(data: bytes):
    with _PDFIUM_LOCK:
        document = pdfium.PdfDocument(data)
    try:
        yield document
    finally:
        with _PDFIUM_LOCK:
            document.close()


def _raster(document: pdfium.PdfDocument, index: int, geometry: PageGeometry, budget: int) -> Image.Image:
    with _PDFIUM_LOCK, closing(document[index]) as page:
        width, height = page.get_size()
        if not all(isfinite(n) and n > 0 for n in (width, height)):
            raise ValueError("Invalid OCR raster dimensions")
        scale = (DPI / 72) * geometry.width / width
        count = ceil(width*scale) * ceil(height*scale)
        if count <= 0 or count > min(MAX_PIXELS, budget):
            raise ValueError("OCR raster exceeds pixel budget")
        with closing(page.render(scale=scale, grayscale=True, draw_annots=False)) as bitmap, bitmap.to_pil() as view:
            return view.convert("L")


def searchable_copy(data: bytes, language: str) -> SearchableCopy:
    from .pdf_edit import _editable, _written
    reader = _editable(data)
    directory = require_language(language)
    from tesserocr import OEM, PSM, PyTessBaseAPI, tesseract_version
    provenance = {"schema_version": "1.0.0", "source_sha256": sha256(data).hexdigest(),
                  "engine": tesseract_version().splitlines()[0], "language": language,
                  "model_sha256": DIGESTS[language]}
    writer = None
    report = []
    glyphs, remaining, pixels = MAX_GLYPHS, MAX_WORDS, MAX_TOTAL_PIXELS
    with PyTessBaseAPI(path=str(directory), lang=language, oem=OEM.LSTM_ONLY, psm=PSM.AUTO) as api, \
            pdfplumber.open(BytesIO(data)) as source, _renderer(data) as renderer:
        with _PDFIUM_LOCK:
            page_count = len(renderer)
        if len(source.pages) != len(reader.pages) or page_count != len(reader.pages):
            raise ValueError("PDF parsers disagree on page count")
        for index, (raw, page) in enumerate(zip(reader.pages, source.pages)):
            with closing(page):
                glyphs -= len(page.chars)
                if glyphs < 0 or len(page.images) > 1000:
                    raise ValueError("Page objects exceed OCR limits")
                native = any(c["text"].strip() for c in page.chars)
                words = []
                if not native or page.images:
                    geometry = PageGeometry.from_pdf(tuple(map(float, raw.mediabox)), tuple(map(float, raw.cropbox)),
                                                     raw.rotation, float(raw.user_unit))
                    with _raster(renderer, index, geometry, pixels) as image:
                        pixels -= image.width * image.height
                        if native:
                            _mask(image, page, geometry)
                        words = _words(api, image, geometry, remaining)
                    if words:
                        remaining -= len(words)
                        if writer is None:
                            writer = PdfWriter(clone_from=reader)
                        _prepend_text(writer, writer.pages[index], geometry, words, index+1, provenance)
                report.append(words)
    return SearchableCopy(_written(writer) if writer is not None else data, report)
