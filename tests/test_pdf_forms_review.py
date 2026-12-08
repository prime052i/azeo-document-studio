from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image, ImageChops, ImageStat
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, NumberObject
import pypdfium2 as pdfium
import pytest
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio.app import app, TOKEN
from azeo_document_studio.pdf_forms import inspect_fields, form_copy
from azeo_document_studio.pdf_renderer import render
from azeo_document_studio.pdf_review import review_copy
from form_samples import form_pages


def rendered_form(data, index):
    from contextlib import closing
    with closing(pdfium.PdfDocument(data)) as doc:
        doc.init_forms()
        with closing(doc[index]) as page, closing(page.render(scale=1.5)) as bitmap:
            return bitmap.to_pil().convert("RGB")


def test_form_copy_then_flatten_visible_appearance():
    source=form_pages()
    assert [f.name for f in inspect_fields(source)]==["Unit","Area"]
    filled=form_copy(source,{"Unit":"Pump 04"})
    assert [f.value for f in inspect_fields(filled)]==["Pump 04","OLD"]
    assert inspect_fields(source)[0].value=="OLD"
    flat=form_copy(filled,{},True)
    reader=PdfReader(BytesIO(flat))
    assert not inspect_fields(flat)
    assert "/AcroForm" not in reader.root_object
    for index,(name,value) in enumerate((("Unit","Pump 04"),("Area","OLD"))):
        page=reader.pages[index]
        assert not page["/Annots"] and name in page.extract_text() and value in page.extract_text()
        interactive=rendered_form(filled,index)
        static=Image.open(BytesIO(render(flat,index))).convert("RGB")
        diff=ImageChops.difference(interactive,static)
        assert sum(ImageStat.Stat(diff).mean)/3<1
        bounds=diff.getbbox()
        assert bounds is None or (bounds[0]>=45 and bounds[1]>=120 and bounds[2]<=345 and bounds[3]<=165)
    for bad in ({"bad":"x"},{"Unit":"🧭"},{"Unit":"x"*17}):
        with pytest.raises(ValueError):
            form_copy(source,bad)
    writer=PdfWriter(clone_from=PdfReader(BytesIO(source)))
    writer.pages[0]["/Annots"][0].get_object()[NameObject("/Ff")]=NumberObject(1)
    out=BytesIO();writer.write(out)
    with pytest.raises(ValueError,match="editable text"):
        form_copy(out.getvalue(),{"Unit":"NO"})


def uncompressed():
    out=BytesIO();c=Canvas(out,pagesize=(300,400),invariant=True,pageCompression=0)
    for _ in range(2):
        for i in range(80):
            c.drawString(15,5+i*4,"Measurement reference")
        c.showPage()
    c.save()
    return out.getvalue()


@pytest.mark.parametrize("tool",["stamp","watermark"])
def test_marks_on_selected_pages(tool):
    source=uncompressed()
    result=review_copy(source,tool,"REVIEW","2")
    reader=PdfReader(BytesIO(result))
    assert "/Annots" not in reader.pages[0]
    annot=reader.pages[1]["/Annots"][0].get_object()
    assert annot["/Subtype"]==("/Stamp" if tool=="stamp" else "/Watermark") and annot["/Contents"]=="REVIEW"
    assert render(source,0)==render(result,0)
    delta=ImageChops.difference(Image.open(BytesIO(render(source,1))),Image.open(BytesIO(render(result,1))))
    assert delta.getbbox()
    with pytest.raises(ValueError):
        review_copy(form_pages(),tool,"review","1")


def test_lossless_compression():
    source=uncompressed()
    compressed=review_copy(source,"compress")
    assert len(compressed)<len(source)
    for index in range(2):
        assert render(source,index)==render(compressed,index)
        assert PdfReader(BytesIO(compressed)).pages[index].extract_text()==PdfReader(BytesIO(source)).pages[index].extract_text()
    assert len(review_copy(compressed,"compress"))<=len(compressed)


def test_form_api():
    client=TestClient(app); headers={"X-Azeo-Token":TOKEN}
    key=client.post("/api/documents",headers=headers,files={"file":("form.pdf",form_pages())}).json()["id"]
    route=f"/api/documents/{key}"
    try:
        assert client.get(route+"/fields").status_code==403
        assert client.get(route+"/fields",headers=headers).json()[0]["name"]=="Unit"
        pdf=client.post(route+"/form-copy",headers=headers,json={"values":{"Unit":"NEW"},"flatten":True})
        assert "NEW" in PdfReader(BytesIO(pdf.content)).pages[0].extract_text()
    finally:
        client.delete(route,headers=headers)
