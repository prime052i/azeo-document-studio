"""Write portable Markdown and provenance from the same output positions."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO, StringIO
from itertools import chain
import json
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from .document_model import LegacyPage, NativeDocument, NativePage, PageAsset, SCHEMA_VERSION

MAX_PACKAGE_BYTES = 128 * 1024 * 1024
Span = tuple[int, int]


@dataclass
class PageRanges:
    text_start: int
    tables: dict[int, Span]
    image: Span


def cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _table_markdown(rows: list[list[str]]) -> str:
    width = max(map(len, rows))
    lines = []
    for row in rows:
        values = [cell(value) for value in row] + [""] * (width - len(row))
        lines.append("| " + " | ".join(values) + " |")
    lines.insert(1, "| " + " | ".join(["---"] * width) + " |")
    return "\n".join(lines)


def _page_image_path(number: int) -> str:
    return f"assets/page_{number:04d}.png"


def _write_markdown(pages: list[LegacyPage]) -> tuple[str, list[PageRanges]]:
    output = StringIO()
    ranges = []

    def section(value: str) -> Span:
        if output.tell():
            output.write("\n\n")
        start = output.tell()
        output.write(value)
        return start, output.tell()

    for page in pages:
        number = page["page"]
        section(f"## Page {number}")
        start, _ = section(page["text"] or "*No native text extracted; see page image.*")
        tables = {}
        for index, rows in enumerate(page["tables"], 1):
            if rows and rows[0]:
                section(f"### Detected table {index} (may duplicate page text)")
                tables[index] = section(_table_markdown(rows))
        image = section(f"![Original page {number}]({_page_image_path(number)})")
        ranges.append(PageRanges(start, tables, image))
    return output.getvalue() + "\n", ranges


def markdown(pages: list[LegacyPage]) -> str:
    return _write_markdown(pages)[0]


def _page_record(page: NativePage, ranges: PageRanges, asset: PageAsset) -> dict:
    blocks = []
    for line in page.lines:
        start = ranges.text_start + line.text_start
        blocks.append({"id": line.id, "type": "native_line", "bbox": line.bbox,
                       "text": line.text, "markdown_range": (start, start + len(line.text))})
    for index, table in enumerate(page.tables, 1):
        if index not in ranges.tables:
            raise ValueError(f"Missing Markdown output for detected table {table.id}")
        blocks.append({"id": table.id, "type": "detected_table", "bbox": table.bbox,
                       "rows": table.rows, "markdown_range": ranges.tables[index]})

    geometry = page.geometry
    warnings = page.legacy()["warnings"]
    if any(x0 < 0 or y0 < 0 or x1 > geometry.width or y1 > geometry.height
           for x0, y0, x1, y1 in (b["bbox"] for b in blocks)):
        warnings.append("Native content extends outside the visible page")
    return {"id": f"p{page.number}", "number": page.number, "geometry": asdict(geometry),
            "blocks": blocks, "image_objects": page.image_objects, "warnings": warnings,
            "page_image": {**asdict(asset), "bbox": (0, 0, geometry.width, geometry.height),
                           "markdown_range": ranges.image}}


def _json(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")


def _json_array(items: Iterable[object]) -> Iterator[bytes]:
    yield b"["
    for index, item in enumerate(items):
        if index:
            yield b","
        yield _json(item)
    yield b"]"


def write_package(data: bytes, doc: NativeDocument, render: Callable[[bytes, int], bytes],
                  *, layout: bool = False) -> bytes:
    projection = None
    if layout:
        from .docling_layout import project
        projection = project(data, doc)
    pages = doc.legacy_pages()
    content, ranges = _write_markdown(pages)
    output = BytesIO()
    remaining = MAX_PACKAGE_BYTES

    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        def write(name: str, chunks: Iterable[bytes]) -> None:
            nonlocal remaining
            with archive.open(name, "w") as member:
                for chunk in chunks:
                    if len(chunk) > remaining:
                        raise ValueError("Markdown package exceeds the uncompressed output budget")
                    member.write(chunk)
                    remaining -= len(chunk)

        write("source.pdf", [data])
        write("document.md", [content.encode("utf-8")])
        write("document.json", _json_array(pages))

        assets = []
        for page in doc.pages:
            png = render(data, page.number - 1)
            path = _page_image_path(page.number)
            with Image.open(BytesIO(png)) as image:
                width, height = image.size
            assets.append(PageAsset(f"p{page.number}-image", path, sha256(png).hexdigest(), width, height))
            write(path, [png])

        model_path = "document-model.json"
        metadata = {
            "schema_version": SCHEMA_VERSION, "source_sha256": doc.source_sha256,
            "native_engine": {"name": "pdfplumber", "version": version("pdfplumber"),
                              "pdfminer_version": version("pdfminer.six")},
            "render_engine": {"name": "pypdfium2", "version": version("pypdfium2")},
            "markdown_path": "document.md", "markdown_range_unit": "unicode_code_point",
        }
        # Append the pages array one record at a time so the second copy of the
        # serialized model in memory is bounded by one page.
        records = (_page_record(page, spans, asset)
                   for page, spans, asset in zip(doc.pages, ranges, assets, strict=True))
        write(model_path, chain([_json(metadata)[:-1], b',"pages":'], _json_array(records), [b"}"]))
        profile = {}
        if projection is not None:
            reading_order, record = projection
            write("reading-order.md", [reading_order.encode("utf-8")])
            write("native-layout.json", [_json(record)])
            profile = {"layout": {"model": "native-layout.json", "markdown": "reading-order.md"}}
        write("manifest.json", [_json({
            **profile,
            "source_sha256": doc.source_sha256, "page_count": len(pages),
            "document_model": model_path, "schema_version": SCHEMA_VERSION,
            "quality": "baseline; not verified",
            "limitations": ["No OCR or semantic reading order", "Tables may duplicate native text",
                            "Full page images preserve appearance, not isolated figures"],
        })])
    return output.getvalue()
