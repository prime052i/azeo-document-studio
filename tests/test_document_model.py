"""Synthetic source landmarks are specified in PDF coordinates independently of the adapter."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from markdown_it import MarkdownIt
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import FloatObject, NameObject, RectangleObject
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio import core, markdown_package, native_pdf
from azeo_document_studio.app import TOKEN, app
from azeo_document_studio.document_model import PageGeometry


def landmark_pdf(rotation: int = 0, unit: float = 1) -> bytes:
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=(300, 240), invariant=True)
    canvas.setFillColorRGB(1, 0, 0)
    canvas.rect(70, 90, 20, 20, stroke=0, fill=1)
    canvas.setFillColorRGB(0, 0, 0)
    canvas.setFont("Helvetica", 12)
    canvas.drawString(80, 125, "Q")
    canvas.drawString(5, 15, "A")  # On the media but outside the visible crop.
    canvas.showPage()
    for y in (95, 125, 155):
        canvas.line(60, y, 180, y)
    for x in (60, 120, 180):
        canvas.line(x, 95, x, 155)
    for y in (140, 110):
        canvas.drawString(64, y, "Café")
        canvas.drawString(124, y, "-0.82")
    canvas.showPage()
    canvas.rect(40, 40, 40, 40, fill=1)
    canvas.save()
    writer = PdfWriter()
    for page in PdfReader(buffer).pages:
        writer.add_page(page)
    first = writer.pages[0]
    first.mediabox = RectangleObject((-15, 10, 285, 230))
    first.cropbox = RectangleObject((20, 40, 260, 190))
    first.rotate(rotation)
    first[NameObject("/UserUnit")] = FloatObject(unit)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.mark.parametrize(("rotation", "marker", "glyph_center", "size"), [
    (0, (60, 90), (64.67, 61.48), (240, 150)),
    (90, (60, 60), (88.52, 64.67), (150, 240)),
    (180, (180, 60), (175.33, 88.52), (240, 150)),
    (270, (90, 180), (61.48, 175.33), (150, 240)),
])
@pytest.mark.parametrize("unit", [1, 2])
def test_geometry_and_render_alignment(rotation, marker, glyph_center, size, unit):
    data = landmark_pdf(rotation, unit)
    page = native_pdf.extract_document(data).pages[0]
    g = page.geometry
    assert g.media_box == (-15, 10, 285, 230)
    assert g.crop_box == (20, 40, 260, 190)
    assert (g.width, g.height) == tuple(v * unit for v in size)
    point = g.pdf_to_page.point(80, 100)
    assert point == tuple(v * unit for v in marker)
    for x, y in [(20, 40), (260, 190), (80, 100), (-15, 10)]:
        assert g.pdf_to_page.pdf_point(*g.pdf_to_page.point(x, y)) == pytest.approx((x, y))
    glyph = next(line for line in page.lines if line.text == "Q")
    x0, y0, x1, y1 = glyph.bbox
    assert ((x0+x1)/2/unit, (y0+y1)/2/unit) == pytest.approx(glyph_center, abs=0.1)

    with Image.open(BytesIO(core.render(data, 0))) as png:
        pixel = (round(point[0] * png.width / g.width), round(point[1] * png.height / g.height))
        assert png.convert("RGB").getpixel(pixel) == (255, 0, 0)
        box = (int(x0 * png.width / g.width), int(y0 * png.height / g.height),
               round(x1 * png.width / g.width), round(y1 * png.height / g.height))
        assert png.convert("L").crop(box).getextrema()[0] < 64


def test_source_map_upgrade_and_api():
    legacy = Path(__file__).parent / "fixtures" / "native-map-0.1.zip"
    before = legacy.read_bytes()
    with ZipFile(legacy) as old, TestClient(app, headers={"X-Azeo-Token": TOKEN}) as client:
        source = old.read("source.pdf")
        original_pages = json.loads(old.read("document.json"))
        original_members = set(old.namelist())
        upload = client.post("/api/documents", files={"file": ("old.pdf", source)})
        upload.raise_for_status()
        path = "/api/documents/" + upload.json()["id"]
        try:
            preview = client.get(path + "/text")
            preview.raise_for_status()
            response = client.get(path + "/export/md")
            response.raise_for_status()
        finally:
            assert client.delete(path).status_code == 200
    assert legacy.read_bytes() == before

    with ZipFile(BytesIO(response.content)) as archive:
        assert archive.testzip() is None
        assert archive.read("source.pdf") == source
        md = archive.read("document.md").decode()
        pages = json.loads(archive.read("document.json"))
        assert pages == original_pages
        assert original_members <= set(archive.namelist())
        assert preview.json() == {"pages": pages, "markdown": md}
        assert all(set(p) == {"page", "text", "tables", "image_objects", "warnings"} for p in pages)
        manifest = json.loads(archive.read("manifest.json"))
        model = json.loads(archive.read(manifest["document_model"]))
        schema_path = Path(__file__).parents[1] / "docs" / "schemas" / "document-model-1.0.0.json"
        schema = json.loads(schema_path.read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(model)
        assert model["schema_version"] == manifest["schema_version"] == "1.0.0"
        assert model["source_sha256"] == sha256(source).hexdigest()
        assert model["native_engine"]["name"] == "pdfplumber" and model["native_engine"]["version"]
        assert [p["number"] for p in model["pages"]] == [1, 2, 3]
        assert "outside the visible page" in " ".join(model["pages"][0]["warnings"])
        assert not model["pages"][2]["blocks"]
        assert "OCR required" in " ".join(model["pages"][2]["warnings"])
        seen = set()
        table_page = model["pages"][1]
        lines = [b for b in table_page["blocks"] if b["type"] == "native_line"]
        assert [b["text"] for b in lines] == ["Café -0.82"] * 2
        assert lines[0]["markdown_range"][1] < lines[1]["markdown_range"][0]
        for page in model["pages"]:
            asset = page["page_image"]
            link = md[slice(*asset["markdown_range"])]
            assert link == f'![Original page {page["number"]}]({asset["path"]})'
            image_bytes = archive.read(asset["path"])
            assert sha256(image_bytes).hexdigest() == asset["sha256"]
            with Image.open(BytesIO(image_bytes)) as image:
                assert image.size == (asset["width_px"], asset["height_px"])
            for block in page["blocks"]:
                assert block["id"] not in seen
                seen.add(block["id"])
                mapped = md[slice(*block["markdown_range"])]
                if block["type"] == "native_line":
                    assert mapped == block["text"]
                else:
                    assert block["type"] == "detected_table"
                    assert block["bbox"] == [60, 85, 180, 145]
                    assert block["rows"] == [["Café", "-0.82"]] * 2
                    html = MarkdownIt("commonmark").enable("table").render(mapped)
                    assert "<table>" in html and "<td>-0.82</td>" in html
        assert len(seen) == 5

    with ZipFile(BytesIO(core.convert(source, "md")[0])) as second:
        assert json.loads(second.read(manifest["document_model"])) == model


def test_limits_and_invalid_geometry(monkeypatch):
    source = landmark_pdf()
    with monkeypatch.context() as scoped:
        scoped.setattr(native_pdf, "MAX_GLYPHS", 1)
        with pytest.raises(ValueError, match="glyph budget"):
            core.extract(source)
    with monkeypatch.context() as scoped:
        scoped.setattr(native_pdf, "MAX_TABLE_CELLS", 3)
        with pytest.raises(ValueError, match="cell budget"):
            core.convert(source, "md")
    monkeypatch.setattr(markdown_package, "MAX_PACKAGE_BYTES", len(source) + 1)
    with pytest.raises(ValueError, match="output budget"):
        core.convert(source, "md")
    with pytest.raises(ValueError, match="intersection"):
        PageGeometry.from_pdf((0, 0, 20, 20), (30, 30, 40, 40), 90, 1)
    with pytest.raises(ValueError, match="rotation"):
        PageGeometry.from_pdf((0, 0, 20, 20), (0, 0, 20, 20), 45, 1)


def test_embedded_image_and_clipped_crop():
    buffer = BytesIO()
    canvas = Canvas(buffer, pagesize=(100, 80), invariant=True)
    with Image.new("RGB", (3, 3), "blue") as swatch:
        canvas.drawInlineImage(swatch, 40, 30, 10, 10)
    canvas.save()
    writer = PdfWriter()
    page = writer.add_page(PdfReader(buffer).pages[0])
    page.cropbox = RectangleObject((-10, -10, 70, 90))
    output = BytesIO()
    writer.write(output)
    packed, _ = core.convert(output.getvalue(), "md")
    with ZipFile(BytesIO(packed)) as archive:
        page = json.loads(archive.read("document-model.json"))["pages"][0]
        assert page["blocks"] == [] and page["image_objects"] == 1
        assert page["geometry"]["crop_box"] == [-10, -10, 70, 90]
        asset = page["page_image"]
        assert asset["bbox"] == [0, 0, 70, 80]
        with Image.open(BytesIO(archive.read(asset["path"]))) as png:
            assert png.size == (105, 120)
            assert png.convert("RGB").getpixel((68, 68)) == (0, 0, 255)


def test_invalid_pdf_error_at_upload():
    with TestClient(app, headers={"X-Azeo-Token": TOKEN}) as client:
        result = client.post("/api/documents", files={"file": ("incomplete.pdf", b"%PDF-1.4\n")})
        assert result.status_code == 400
        assert result.json()["detail"] == "Could not read the PDF page tree"
