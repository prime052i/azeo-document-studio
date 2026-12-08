from contextlib import closing
from io import BytesIO

import pypdfium2 as pdfium
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio.app import TOKEN, app
from azeo_document_studio.pdf_edit import Arrange, Merge, RegionEdit, Rotate, apply_edit, parse_edit
from azeo_document_studio.pdf_renderer import render
from azeo_document_studio.pdf_viewer import document_text, outline
from test_document_model import landmark_pdf


def labeled():
    out = BytesIO()
    canvas = Canvas(out, pagesize=(300, 200), invariant=True)
    for label in ("One", "Two", "Three"):
        canvas.drawString(20, 100, label)
        canvas.showPage()
    canvas.save()
    writer = PdfWriter(clone_from=PdfReader(out))
    writer.add_metadata({"/Title": "Project"})
    writer.add_outline_item("Second", 1)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def words(data):
    with closing(pdfium.PdfDocument(data)) as doc:
        return document_text(doc)


def test_reorder_extract_and_merge_keep_usable_destinations():
    source = labeled()
    original = words(source)
    edited = apply_edit(source, Arrange((2, 1)))
    with closing(pdfium.PdfDocument(edited)) as doc:
        assert document_text(doc) == ["Three", "Two"]
        assert outline(doc) == [{"level": 0, "page": 1, "title": "Second"}]
    info = PdfReader(BytesIO(edited)).metadata
    assert info.title == "Project" and isinstance(info["/Trapped"], NameObject)
    merged = apply_edit(edited, Merge(), source)
    with closing(pdfium.PdfDocument(merged)) as doc:
        assert document_text(doc) == ["Three", "Two", *original]
        assert [item["page"] for item in outline(doc)] == [1, 3]
    assert words(source) == original


@pytest.mark.parametrize("angle", [0,90,180,270])
def test_standard_marks_and_crop_use_display_coordinates(angle):
    source = landmark_pdf(angle, 2)
    with Image.open(BytesIO(render(source, 0, 2))) as raw:
        before = raw.convert("RGB")
    for kind, subtype in [("highlight","/Highlight"), ("note","/Text")]:
        result = apply_edit(source,RegionEdit(kind,0,(.1,.15,.45,.55),"Inspect"))
        reader = PdfReader(BytesIO(result))
        mark = reader.pages[0]["/Annots"][0].get_object()
        assert (mark["/Subtype"],mark["/Contents"]) == (subtype,"Inspect")
        with Image.open(BytesIO(render(result, 0, 2))) as after:
            bounds = ImageChops.difference(before,after.convert("RGB")).getbbox()
            assert bounds is not None
            x0,y0,x1,y1 = bounds
            # A note uses the reader's icon size. Highlight fills the specified region.
            assert (x0,y0) == pytest.approx((before.width*.1,before.height*.15),abs=1)
            if kind == "highlight":
                assert (x1,y1) == pytest.approx((before.width*.45,before.height*.55),abs=1)
        assert "/Annots" not in PdfReader(BytesIO(source)).pages[0]
    clipped = apply_edit(source,RegionEdit("crop",0,(0,.25,.5,.75)))
    with Image.open(BytesIO(render(clipped,0,2))) as after:
        assert after.size == (before.width//2,before.height//2)
        expected = before.crop((0,round(before.height*.25),before.width//2,round(before.height*.75)))
        assert ImageChops.difference(after.convert("RGB"),expected).getbbox() is None


def test_existing_annotation_survives_page_reorder_and_reopen():
    annotated = apply_edit(labeled(), RegionEdit("note", 1, (.2, .25, .4, .5), "Reviewer note"))
    result = apply_edit(annotated, Arrange((1, 0)))
    page = PdfReader(BytesIO(result)).pages[0]
    assert page["/Annots"][0].get_object()["/Contents"] == "Reviewer note"
    with closing(pdfium.PdfDocument(result)) as doc:
        assert document_text(doc) == ["Two", "One"]


def test_legacy_browser_organizer_retains_repeats_rotation_and_metadata():
    from azeo_document_studio.core import manipulate
    source = labeled()
    output = manipulate(source, [1,0,1],90)
    result = PdfReader(BytesIO(output))
    assert [p.extract_text().strip() for p in result.pages] == ["Two","One","Two"]
    assert [p.rotation for p in result.pages] == [90,90,90]
    assert result.metadata.title == "Project"
    assert PdfReader(BytesIO(source)).pages[1].rotation == 0


def test_guarded_catalog_and_input_validation():
    for spec in [{"kind":"rotate","page":False,"degrees":90},{"kind":"note","page":0,"rect":[0,0,1],"text":"x"},
                 {"kind":"arrange","pages":[0,"1"]}]:
        with pytest.raises(ValueError):
            parse_edit(spec)
    source = labeled()
    for edit in [RegionEdit("crop",0,(0,0,2,1)), Rotate(0,20), Arrange((0,0)), Merge()]:
        with pytest.raises(ValueError):
            apply_edit(source,edit)
    for key in ["/Perms", "/AcroForm", "/StructTreeRoot"]:
        writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
        writer.root_object[NameObject(key)] = DictionaryObject()
        buf = BytesIO()
        writer.write(buf)
        with pytest.raises(ValueError):
            apply_edit(buf.getvalue(), Arrange((0,)))


def test_edited_copy_api_keeps_uploaded_source():
    with TestClient(app) as client:
        source = labeled()
        client.headers.update({"X-Azeo-Token": TOKEN})
        opened = client.post("/api/documents",files={"file":("test.pdf",source)}).json()["id"]
        url = f"/api/documents/{opened}"
        try:
            job = {"edit":{"kind":"arrange","pages":[2,0]}}
            response = client.post(url+"/edited-copy",json=job)
            assert response.status_code == 200 and words(response.content) == ["Three","One"]
            assert client.post(url+"/edited-copy",json={"edit":{"kind":"merge"}}).status_code == 400
            merged = client.post(url+"/edited-copy", json={"edit":{"kind":"merge"},"additional_document_id":opened})
            assert merged.status_code == 200 and len(words(merged.content)) == 6
            assert [p["text"] for p in client.get(url+"/text").json()["pages"]] == ["One","Two","Three"]
        finally:
            client.delete(url).raise_for_status()
