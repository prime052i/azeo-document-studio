from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DictionaryObject
import pytest

from azeo_document_studio.app import app, TOKEN
from azeo_document_studio.pdf_edit import apply_edit, parse_edit
from azeo_document_studio.pdf_objects import ObjectEdit, page_objects
from azeo_document_studio.pdf_renderer import render
from object_samples import object_pages


def img(data,index=0):
    return Image.open(BytesIO(render(data,index,1))).convert("RGB")


def test_text_isolated_preserves_other_occurrences_and_metrics():
    source = object_pages()
    first,second,*pictures = page_objects(source,0)
    assert first.text == second.text == "CHANNEL 08" and first.font=="Helvetica"
    assert len(pictures)==2 and all(item.kind=="image" for item in pictures)
    result = apply_edit(source,ObjectEdit("text-object",0,second.id,text="INPUT 08"))
    assert PdfReader(BytesIO(result)).pages[0].extract_text().splitlines()[:2]==["CHANNEL 08","INPUT 08"]
    assert PdfReader(BytesIO(result)).pages[1].extract_text().count("CHANNEL 08")==2
    before,after=img(source),img(result)
    x0,y0,x1,y1=ImageChops.difference(before,after).getbbox()
    assert 29<=x0<x1<=150 and 73<=y0<y1<=91
    assert img(source,1).tobytes()==img(result,1).tobytes()
    for text in ("OVERWIDE CHANNEL TEXT","Ω",""):
        with pytest.raises(ValueError):
            apply_edit(source,ObjectEdit("text-object",0,second.id,text=text))
    with pytest.raises(ValueError,match="changed"):
        apply_edit(result,ObjectEdit("text-object",0,first.id,text="TEST"))


def test_shared_image_moves_only_one_placement():
    source = object_pages()
    _,_,first,last=page_objects(source,0)
    result=apply_edit(source,ObjectEdit("image-object",0,first.id,rect=(.1,.35,.4,.55)))
    unchanged,new=img(source),img(result)
    assert unchanged.getpixel((50,330))==(40,110,164) and new.getpixel((50,330))==(255,255,255)
    assert new.getpixel((75,180)) == new.getpixel((180,330)) == (40,110,164)
    assert img(result,1).tobytes()==img(source,1).tobytes()
    objects=page_objects(result,0)
    assert objects[-1].bounds==last.bounds and objects[-2].bounds==pytest.approx((.1,.35,.4,.55))
    with pytest.raises(ValueError,match="region"):
        apply_edit(source,ObjectEdit("image-object",0,first.id,rect=(.4,.9,.2,1.)))


def test_rotation_crop_font_and_shared_content():
    writer = PdfWriter(clone_from=PdfReader(BytesIO(object_pages())))
    writer.pages[1][NameObject("/Contents")] = writer.pages[0].raw_get("/Contents")
    writer.pages[0].cropbox.lower_left=(10,20)
    writer.pages[0].rotate(90)
    buf=BytesIO();writer.write(buf)
    source=buf.getvalue()
    image=next(s for s in page_objects(source,0) if s.kind=="image")
    result=apply_edit(source,ObjectEdit("image-object",0,image.id,rect=(.1,.2,.5,.6)))
    assert page_objects(result,0)[-2].bounds==pytest.approx((.1,.2,.5,.6))
    assert img(source,1).tobytes()==img(result,1).tobytes()
    writer.pages[0]["/Resources"]["/Font"]["/F1"][NameObject("/Encoding")] = DictionaryObject()
    buf=BytesIO();writer.write(buf)
    assert all(item.kind=="image" for item in page_objects(buf.getvalue(),0))


def test_objects_api_and_edit_discovery():
    client=TestClient(app)
    headers={"X-Azeo-Token":TOKEN}
    key=client.post("/api/documents",files={"file":("sample.pdf",object_pages())},headers=headers).json()["id"]
    try:
        path=f"/api/documents/{key}/objects/0"
        assert client.get(path).status_code==403
        objects=client.get(path,headers=headers).json()
        edit={"kind":"text-object","page":0,"object_id":objects[0]["id"],"text":"INPUT 04"}
        response=client.post(f"/api/documents/{key}/edited-copy",json={"edit":edit},headers=headers)
        assert "INPUT 04" in PdfReader(BytesIO(response.content)).pages[0].extract_text()
        assert client.get(path,headers=headers).json()==objects
        with pytest.raises(ValueError):
            parse_edit({**edit,"unexpected":"field"})
    finally:
        client.delete("/api/documents/"+key,headers=headers)
