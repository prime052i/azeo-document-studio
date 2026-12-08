"""Coordinates and reading-order labels are specified by the fixture's authoring instructions."""
from io import BytesIO
from pathlib import Path
import json
from zipfile import ZipFile

from fastapi.testclient import TestClient
import pytest
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio import core, docling_layout
from azeo_document_studio.app import TOKEN, app

# Pages are 420 x 360 points. The paint order deliberately differs from reading order.
LEFT = ["Flow rate 12", "Return -3.25", "Repeat value"]
RIGHT = ["Outlet 6", "Limit 0.02", "Repeat value"]
TITLE = "Instrument calibration report for the inlet and outlet measurements"


def engineering_pdf() -> bytes:
    output = BytesIO()
    c = Canvas(output, pagesize=(420, 360), invariant=True)
    c.setFont("Helvetica", 11)
    for index in (2, 0, 1):
        c.drawString(256, 270 - 30 * index, RIGHT[index])
        c.drawString(24, 270 - 30 * index, LEFT[index])
    c.drawString(24, 320, TITLE)
    c.showPage()
    c.setFont("Helvetica", 12)
    c.drawString(45, 200, "Second paragraph.")
    c.drawString(45, 285, "First paragraph.")
    c.showPage()
    c.line(50, 50, 80, 80)
    c.save()
    return output.getvalue()


def test_missing_provider_and_unchanged_default(monkeypatch):
    monkeypatch.setattr(docling_layout, "available", lambda: False)
    data = engineering_pdf()
    with pytest.raises(ValueError, match="layout extra"):
        core.convert(data, "md", "layout")
    with ZipFile(BytesIO(core.convert(data, "md")[0])) as archive:
        assert "native-layout.json" not in archive.namelist()
        assert archive.read("source.pdf") == data
    assert "Markdown package with native reading order" not in TestClient(app).get("/").text


@pytest.mark.skipif(not docling_layout.available(), reason="optional pinned Docling layout extra")
def test_offline_layout_export_and_mapping(monkeypatch):
    import socket
    def no_network(*args, **kwargs):
        raise AssertionError("native extraction requested a network connection")
    monkeypatch.setattr(socket.socket, "connect", no_network)
    client = TestClient(app)
    assert "Markdown package with native reading order" in client.get("/").text
    data = engineering_pdf()
    headers = {"X-Azeo-Token": TOKEN}
    doc = client.post("/api/documents", files={"file": ("Calibration.pdf", data)}, headers=headers).json()["id"]
    try:
        response = client.get(f"/api/documents/{doc}/export/md?mode=layout", headers=headers)
        assert response.status_code == 200, response.text[:200]
    finally:
        client.delete(f"/api/documents/{doc}", headers=headers)
    with ZipFile(BytesIO(response.content)) as archive:
        assert archive.testzip() is None and archive.read("source.pdf") == data
        manifest = json.loads(archive.read("manifest.json"))
        model = json.loads(archive.read(manifest["layout"]["model"]))
        assert model["source_sha256"] == manifest["source_sha256"]
        from jsonschema import validate
        schema = Path(__file__).parents[1] / "docs/schemas/native-layout-1.0.0.json"
        validate(model, json.loads(schema.read_text()))
        text = archive.read(model["markdown_path"]).decode()
        pages = model["pages"]
        assert [p["method"] for p in pages] == ["two_columns", "single_column", "page_image"]
        assert pages[2]["review"] and pages[2]["page_image"]["source_id"] == "p3-image"
        assert "assets/page_0003.png" in text[slice(*pages[2]["page_image"]["markdown_range"])]
        for page, labels in zip(pages, [[TITLE, *LEFT, *RIGHT], ["First paragraph.", "Second paragraph."], []], strict=True):
            words = {item["id"]: item for item in page["words"]}
            consumed = []
            output = []
            for block in page["blocks"]:
                start, end = block["markdown_range"]
                mapped = text[start:end]
                assert mapped == " ".join(words[key]["text"] for key in block["source_ids"])
                consumed.extend(block["source_ids"])
                output.append(mapped)
            assert output == labels
            assert len(consumed) == len(words) and set(consumed) == words.keys()
        l = pages[0]["blocks"][1]["bbox"]
        r = pages[0]["blocks"][4]["bbox"]
        assert abs(l[0] - 24) < 0.1 and abs(r[0] - 256) < 0.1
        assert l[1] < 90 < l[3] and r[1] < 90 < r[3]


@pytest.mark.skipif(not docling_layout.available(), reason="optional pinned Docling layout extra")
def test_rotated_and_clipped_content_preserves_source_order():
    from azeo_document_studio.native_pdf import extract_document
    with ZipFile(Path(__file__).parent / "fixtures/native-map-0.1.zip") as old:
        data = old.read("source.pdf")
    native = extract_document(data)
    text, report = docling_layout.project(data, native)
    page = report["pages"][0]
    assert page["method"] == "source_order" and page["review"]
    for line, mapped in zip(native.pages[0].lines, page["blocks"], strict=True):
        assert mapped["source_ids"] == (line.id,)
        start, end = mapped["markdown_range"]
        assert text[start:end] == line.text


@pytest.mark.skipif(not docling_layout.available(), reason="optional pinned Docling layout extra")
def test_translated_crop_and_user_unit():
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import FloatObject, NameObject, RectangleObject
    from azeo_document_studio.native_pdf import extract_document
    output = BytesIO()
    c = Canvas(output, pagesize=(300, 260), invariant=True)
    c.drawString(90, 130, "Verified")
    c.save()
    writer = PdfWriter()
    page = writer.add_page(PdfReader(BytesIO(output.getvalue())).pages[0])
    page.cropbox = RectangleObject([50, 50, 250, 230])
    page[NameObject("/UserUnit")] = FloatObject(2)
    cropped = BytesIO()
    writer.write(cropped)
    data = cropped.getvalue()
    text, report = docling_layout.project(data, extract_document(data))
    assert "Verified" in text and report["pages"][0]["method"] == "single_column"
    box = report["pages"][0]["words"][0]["bbox"]
    assert abs(box[0] - 80) < 0.1 and box[1] < 200 < box[3]


def test_narrow_column_gap_and_ragged_ends():
    from azeo_document_studio.document_model import NativePage, PageGeometry
    from azeo_document_studio.native_layout import Run, order_words
    bounds = (0.0, 0.0, 420.0, 360.0)
    geometry = PageGeometry.from_pdf(bounds, bounds, 0, 1.0)
    words = []
    for i, end in enumerate([168, 172, 181, 205, 197]):
        y = 24.0 + 16 * i
        words.append(Run(f"Left{i}", (20, y, end, y+11), (f"l{i}",)))
        words.append(Run(f"Right{i}", (210, y+2, 355, y+13), (f"r{i}",)))
    page = NativePage(1, geometry, " ".join(w.text for w in words), [], [], 0)
    ordered = order_words(page, words)
    assert ordered.method == "two_columns"
    assert [r.text for r in ordered.runs] == [f"Left{i}" for i in range(5)] + [f"Right{i}" for i in range(5)]
