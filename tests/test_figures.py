from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
from zipfile import ZipFile

from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio import core
from azeo_document_studio.attachment_metadata import collect
from azeo_document_studio.pdf_renderer import render


def illustrated_pdf(rotation: int = 0) -> bytes:
    buf = BytesIO()
    c = Canvas(buf, pagesize=(400, 400), invariant=True)
    picture = Image.new("RGB", (30, 10), (18, 115, 190))
    c.drawImage(ImageReader(picture), 30, 270, 130, 80)
    c.setFillColorRGB(1, 1, 1)
    c.drawString(55, 310, "Raster overlay")
    c.setFillColorRGB(0, 0, 0)
    c.drawString(30, 251, "Figure 1. Sensor image")
    c.setStrokeColorRGB(0.8, 0.2, 0)
    c.rect(200, 80, 150, 90)
    c.line(200, 80, 345, 160)
    c.drawString(216, 120, "Pressure")
    c.drawString(201, 60, "Fig. 2: Flow chart")
    c.showPage()
    for x in (20, 75, 130):
        c.line(x, 200, x, 260)
    for y in (200, 230, 260):
        c.line(20, y, 130, y)
    c.drawString(20, 180, "Figure 3. Table example")
    c.save()
    w = PdfWriter()
    w.append_pages_from_reader(PdfReader(BytesIO(buf.getvalue())))
    if rotation:
        w.pages[0].rotate(rotation)
    w.add_attachment("../evidence.txt", b"opaque attachment one")
    w.add_attachment("../evidence.txt", b"opaque attachment two")
    result = BytesIO()
    w.write(result)
    return result.getvalue()


def read_catalog(package: ZipFile) -> dict:
    manifest = json.loads(package.read("manifest.json"))
    return json.loads(package.read(manifest["document_assets"]))


def test_labeled_regions_and_pixel_comparison():
    pdf = illustrated_pdf()
    with ZipFile(BytesIO(core.convert(pdf, "md")[0])) as archive:
        assert archive.testzip() is None and archive.read("source.pdf") == pdf
        catalog = read_catalog(archive)
        from jsonschema import validate
        schema = Path(__file__).parents[1] / "docs/schemas/document-assets-1.0.0.json"
        validate(catalog, json.loads(schema.read_text()))
        assert catalog["source_sha256"] == sha256(pdf).hexdigest()
        assert [a["name"] for a in catalog["attachments"]] == ["../evidence.txt"] * 2
        assert all(a["embedded"] for a in catalog["attachments"])
        assert len({a["id"] for a in catalog["attachments"]}) == 2
        assert not any("evidence.txt" in name for name in archive.namelist())
        one, two = catalog["pages"]
        assert not two["figures"] and two["warnings"]
        assert [f["kind"] for f in one["figures"]] == ["raster", "vector"]
        gallery = archive.read(catalog["markdown_path"]).decode()
        native = json.loads(archive.read("document-model.json"))
        lines = {b["id"]: b.get("text") for b in native["pages"][0]["blocks"]}
        with Image.open(BytesIO(render(pdf, 0))) as reference:
            for region, expected, caption in zip(one["figures"], [(30, 50, 160, 130), (200, 230, 350, 320)],
                                                 ["Figure 1. Sensor image", "Fig. 2: Flow chart"], strict=True):
                assert max(abs(a-b) for a, b in zip(region["bbox"], expected, strict=True)) <= 1
                assert lines[region["caption_line_id"]] == caption
                assert region["path"] in gallery[slice(*region["markdown_range"])]
                payload = archive.read(region["path"])
                assert sha256(payload).hexdigest() == region["sha256"]
                with Image.open(BytesIO(payload)) as crop, reference.crop(region["pixel_rect"]) as expected_crop:
                    assert crop.size == expected_crop.size
                    assert ImageChops.difference(crop.convert("RGB"), expected_crop.convert("RGB")).getbbox() is None
                    assert crop.convert("L").getextrema()[0] < crop.convert("L").getextrema()[1]


def test_rotated_raster_crop_and_budget(monkeypatch):
    pdf = illustrated_pdf(90)
    with ZipFile(BytesIO(core.convert(pdf, "md")[0])) as archive:
        page = read_catalog(archive)["pages"][0]
        image = next(f for f in page["figures"] if f["kind"] in {"raster", "mixed"})
        assert image["bbox"] == [270, 30, 350, 160]
        with Image.open(BytesIO(archive.read(image["path"]))) as crop:
            assert crop.size == (120, 195)
    monkeypatch.setattr("azeo_document_studio.figure_package.MAX_CROP_PIXELS", 1)
    with ZipFile(BytesIO(core.convert(pdf, "md")[0])) as archive:
        catalog = read_catalog(archive)
        assert "markdown_path" not in catalog and catalog["pages"][0]["warnings"]
        assert archive.read("source.pdf") == pdf


def test_attachment_associations_never_decode_payload(monkeypatch):
    pdf = illustrated_pdf()
    r = PdfReader(BytesIO(pdf))
    root = r.trailer["/Root"]
    names = root["/Names"]["/EmbeddedFiles"]["/Names"]
    first = names[1]
    root[NameObject("/AF")] = ArrayObject([first])
    annot = DictionaryObject({NameObject("/Subtype"): NameObject("/FileAttachment"), NameObject("/FS"): first})
    r.pages[1][NameObject("/Annots")] = ArrayObject([annot])
    stream = first.get_object()["/EF"]["/F"]
    def no_payload(*_):
        raise AssertionError("decoded attachment")
    monkeypatch.setattr(type(stream), "get_data", no_payload)
    out = collect(r)
    assert len(out) == 2 and set(out[0]["locations"]) == {"document_names", "document_associated", "page_2_annotation"}


def test_attachment_metadata_failure_is_disclosed():
    writer = PdfWriter()
    writer.add_blank_page(width=120, height=120)
    writer.root_object[NameObject("/Names")] = DictionaryObject({
        NameObject("/EmbeddedFiles"): DictionaryObject({NameObject("/Names"): ArrayObject([TextStringObject("incomplete")])})})
    out = BytesIO()
    writer.write(out)
    data = out.getvalue()
    with ZipFile(BytesIO(core.convert(data, "md")[0])) as package:
        assert read_catalog(package)["warnings"]
        assert package.read("source.pdf") == data


def test_original_jpeg_bytes_are_deduplicated_and_rendered_overlays_retained():
    src = BytesIO()
    Image.new("RGB", (40, 20), "orange").save(src, format="JPEG")
    image = ImageReader(BytesIO(src.getvalue()))
    pdf = BytesIO()
    canvas = Canvas(pdf, pagesize=(220, 200), invariant=True)
    for x in [20, 130]:
        canvas.drawImage(image, x, 80, width=60, height=30)
        canvas.drawString(x+3, 90, "ABC")
    canvas.save()
    with ZipFile(BytesIO(core.convert(pdf.getvalue(), "md")[0])) as archive:
        catalog = read_catalog(archive)
        first, second = catalog["pages"][0]["figures"]
        digest = sha256(src.getvalue()).hexdigest()
        assert first["original_images"] == {"image-1": digest}
        assert second["original_images"] == {"image-2": digest}
        assert len(catalog["original_images"]) == 1
        original = catalog["original_images"][0]
        assert original["sha256"] == digest and archive.read(original["path"]) == src.getvalue()
        with Image.open(BytesIO(archive.read(first["path"]))) as crop:
            assert crop.convert("L").getextrema()[0] < 30


def test_optional_assets_do_not_displace_source_and_page_evidence(monkeypatch):
    from azeo_document_studio import markdown_package
    from azeo_document_studio.native_pdf import extract_document
    data = illustrated_pdf()
    required = markdown_package.write_package(data, extract_document(data), render)
    with ZipFile(BytesIO(required)) as baseline:
        limit = sum(m.file_size for m in baseline.infolist()) + 256
    monkeypatch.setattr(markdown_package, "MAX_PACKAGE_BYTES", limit)
    with ZipFile(BytesIO(core.convert(data, "md")[0])) as actual:
        manifest = json.loads(actual.read("manifest.json"))
        assert manifest["asset_warning"] and "document_assets" not in manifest
        assert actual.read("source.pdf") == data and "figures.md" not in actual.read("document.md").decode()
        assert {"assets/page_0001.png", "assets/page_0002.png"} <= set(actual.namelist())


def test_full_page_image_reuses_existing_png():
    pdf = BytesIO()
    c = Canvas(pdf, pagesize=(100, 150), invariant=True)
    c.drawImage(ImageReader(Image.new("RGB", (5, 5), "red")), 0, 0, 100, 150)
    c.save()
    with ZipFile(BytesIO(core.convert(pdf.getvalue(), "md")[0])) as archive:
        region, = read_catalog(archive)["pages"][0]["figures"]
        assert region["path"] == "assets/page_0001.png"
        assert not any(name.startswith("assets/figures/") for name in archive.namelist())


def test_assets_available_through_local_export_endpoint():
    from fastapi.testclient import TestClient
    from azeo_document_studio.app import TOKEN, app
    data = illustrated_pdf()
    with TestClient(app, headers={"X-Azeo-Token": TOKEN}) as client:
        upload = client.post("/api/documents", files={"file": ("figures.pdf", data)})
        upload.raise_for_status()
        url = "/api/documents/" + upload.json()["id"]
        try:
            response = client.get(url + "/export/md")
            response.raise_for_status()
            with ZipFile(BytesIO(response.content)) as archive:
                assert b"[Figures](figures.md)" in archive.read("document.md")
                assert len(read_catalog(archive)["attachments"]) == 2
        finally:
            client.delete(url).raise_for_status()


def test_transparent_image_and_vector_overlay_share_rendered_figure():
    raw = Image.new("RGBA", (12, 10), (255, 0, 0, 0))
    raw.paste((255, 0, 0, 255), (6, 0, 12, 10))
    stream = BytesIO()
    c = Canvas(stream, pagesize=(200, 180), invariant=True)
    c.setFillColorRGB(0, 0, 1)
    c.rect(0, 0, 200, 180, fill=1, stroke=0)
    c.drawImage(ImageReader(raw), 40, 70, 84, 56, mask="auto")
    c.setStrokeColorRGB(0, 1, 0)
    c.line(40, 70, 124, 126)
    c.drawString(40, 53, "Figure 1. Composite")
    c.save()
    with ZipFile(BytesIO(core.convert(stream.getvalue(), "md")[0])) as z:
        region, = read_catalog(z)["pages"][0]["figures"]
        assert region["kind"] == "mixed" and region["original_images"] == {}
        with Image.open(BytesIO(z.read(region["path"]))) as im:
            colors = {rgb for _, rgb in im.convert("RGB").getcolors(im.width * im.height)}
            assert (255, 0, 0) in colors and (0, 0, 255) in colors
            assert any(g > 120 and r < 90 and b < 90 for r, g, b in colors)
