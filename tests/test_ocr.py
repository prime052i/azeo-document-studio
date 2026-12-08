from contextlib import closing
from io import BytesIO

import pypdfium2 as pdfium
import pytest
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject, NumberObject, RectangleObject
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio.ocr_models import available_languages, verified
from azeo_document_studio.ocr_pdf import searchable_copy
from azeo_document_studio.pdf_edit import apply_edit, parse_edit
from azeo_document_studio.pdf_renderer import render

from ocr_samples import LABELS, scan


def require(code):
    if code not in available_languages():
        pytest.skip(f"Pinned local {code} OCR model and optional binding required")


@pytest.mark.parametrize("code", LABELS)
def test_real_language_search_alignment_and_no_duplicate(code):
    require(code)
    source = scan(LABELS[code], native="Existing reference")
    result = searchable_copy(source, code)
    words = result.words[0]
    assert " ".join(w.text for w in words) == LABELS[code]
    assert all(0 <= w.confidence <= 100 and 30 < w.bounds[1] < w.bounds[3] < 110 for w in words)
    assert render(source, 0) == render(result.pdf, 0)
    reader = PdfReader(BytesIO(result.pdf))
    assert reader.outline[0].title == "Test scan"
    assert reader.pages[0]["/Annots"][0].get_object()["/A"]["/URI"] == "https://example.com/"
    assert reader.pages[0].extract_text().count("Existing reference") == 1
    with closing(pdfium.PdfDocument(result.pdf)) as doc, closing(doc[0]) as page, closing(page.get_textpage()) as layer:
        text = layer.get_text_bounded()
        for word in words:
            assert word.text in text
            x0, y0, x1, y1 = word.bounds
            # Search only the visual location where Tesseract found this word.
            bounded = layer.get_text_bounded(x0-1, 150-y1-1, x1+1, 150-y0+1)
            assert word.text in bounded
    repeated = searchable_copy(result.pdf, code)
    assert repeated.words == [[]]
    assert repeated.pdf == result.pdf


def test_ocr_rotation_crop_and_user_unit():
    require("eng")
    # Counter-rotate the page content before applying /Rotate. The displayed scan
    # is upright and its coordinates differ from the backing PDF coordinates.
    writer = PdfWriter(clone_from=PdfReader(BytesIO(scan(LABELS["eng"]))))
    base = writer.pages[0]
    from pypdf import Transformation
    base.add_transformation(Transformation().rotate(90).translate(160, 20))
    base.mediabox = RectangleObject((0, 0, 185, 450))
    base.cropbox = RectangleObject((10, 10, 175, 445))
    base.rotate(90)
    base[NameObject("/UserUnit")] = NumberObject(2)
    data = BytesIO()
    writer.write(data)
    source = data.getvalue()
    result = searchable_copy(source, "eng")
    assert " ".join(w.text for w in result.words[0]) == LABELS["eng"]
    assert render(source, 0) == render(result.pdf, 0)
    assert searchable_copy(result.pdf, "eng").pdf == result.pdf


def test_ocr_models_contract_and_readonly(tmp_path, monkeypatch):
    monkeypatch.setenv("AZEO_OCR_MODELS", str(tmp_path))
    (tmp_path / "eng.traineddata").write_bytes(b"unapproved")
    assert not verified(tmp_path / "eng.traineddata", "bad")
    assert available_languages() == []
    with pytest.raises(ValueError, match="supported OCR language"):
        parse_edit({"kind":"ocr", "language":"../../other"})
    with pytest.raises(ValueError, match="unavailable"):
        apply_edit(scan("A scan"), parse_edit({"kind":"ocr", "language":"eng"}))
    writer = PdfWriter(clone_from=PdfReader(BytesIO(scan("Signed"))))
    writer.root_object[NameObject("/Perms")] = DictionaryObject()
    out = BytesIO()
    writer.write(out)
    with pytest.raises(ValueError, match="read-only"):
        searchable_copy(out.getvalue(), "eng")


def test_native_blank_and_raster_bounds():
    require("eng")
    out = BytesIO()
    canvas = Canvas(out, pagesize=(200, 150), invariant=True)
    canvas.drawString(20, 50, "Existing text")
    canvas.showPage()
    canvas.showPage()
    canvas.save()
    result = searchable_copy(out.getvalue(), "eng")
    assert result.pdf == out.getvalue() and result.words == [[], []]
    writer = PdfWriter()
    writer.add_blank_page(4000, 4000)
    out = BytesIO()
    writer.write(out)
    with pytest.raises(ValueError, match="pixel budget"):
        searchable_copy(out.getvalue(), "eng")


def test_mixed_scan_with_preexisting_third_party_invisible_text():
    require("eng")
    before = scan("October balance")
    reader = PdfReader(BytesIO(before))
    canvas_file = BytesIO()
    canvas = Canvas(canvas_file, pagesize=(410, 150), invariant=True)
    text = canvas.beginText(30, 66)
    text.setTextRenderMode(3)
    text.setFont("Helvetica", 19)
    text.textOut("October")
    canvas.drawText(text)
    canvas.save()
    writer = PdfWriter(clone_from=reader)
    writer.pages[0].merge_page(PdfReader(canvas_file).pages[0])
    source = BytesIO()
    writer.write(source)
    result = searchable_copy(source.getvalue(), "eng")
    assert [word.text for word in result.words[0]] == ["balance"]
    text = PdfReader(BytesIO(result.pdf)).pages[0].extract_text()
    assert text.count("October") == 1 and text.count("balance") == 1


def test_local_searchable_copy_endpoint():
    require("fra")
    from fastapi.testclient import TestClient
    from azeo_document_studio.app import TOKEN, app
    source = scan(LABELS["fra"])
    with TestClient(app, headers={"X-Azeo-Token":TOKEN}) as client:
        assert 'value="ocr-fra"' in client.get("/").text
        identifier = client.post("/api/documents", files={"file":("school.pdf", source)}).json()["id"]
        path = f"/api/documents/{identifier}"
        try:
            response = client.post(path+"/edited-copy", json={"edit":{"kind":"ocr","language":"fra"}})
            assert response.status_code == 200 and response.headers["content-type"] == "application/pdf"
            assert "française" in PdfReader(BytesIO(response.content)).pages[0].extract_text()
            import json
            from hashlib import sha256
            form = PdfReader(BytesIO(response.content)).pages[0]["/Resources"]["/XObject"]["/AzeoOCR"]
            evidence = json.loads(form["/AzeoOCREvidence"].get_data())
            assert evidence["source_sha256"] == sha256(source).hexdigest()
            assert evidence["page"] == 1 and evidence["language"] == "fra"
            assert evidence["words"][0]["text"] == "École"
            assert client.get(path+"/text").json()["pages"][0]["text"] == ""
        finally:
            assert client.delete(path).status_code == 200
