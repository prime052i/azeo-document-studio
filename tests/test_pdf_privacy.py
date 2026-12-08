from contextlib import closing
from io import BytesIO

from pypdf import PdfReader
import pypdfium2 as pdfium
import pytest

from azeo_document_studio.pdf_privacy import Redaction, encrypt_copy, redacted_copy


from privacy_samples import privacy_sample


def test_redaction_rebuilds_every_page_from_sanitized_pixels():
    source=privacy_sample()
    clean=redacted_copy(source,[Redaction(0,(.1,.45,.8,.58))])
    result=PdfReader(BytesIO(clean))
    assert len(result.pages)==2 and not result.attachments and not result.outline
    assert "PRIVATE FIXTURE" not in str(result.metadata)
    assert b"PRIVATE FIXTURE" not in clean
    with closing(pdfium.PdfDocument(clean)) as independent:
        for index,page in enumerate(result.pages):
            assert "/Annots" not in page and not page.extract_text().strip()
            assert "/Contents" in page and len(page.images)==1
            assert page.images[0].image.size==(600,800)
            assert all(op in {b"cm",b"BT",b"Tf",b"TL",b"ET",b"q",b"Do",b"Q"} for _,op in page.get_contents().operations)
            with closing(independent[index]) as native,closing(native.get_textpage()) as layer:
                assert layer.count_chars()==0
            if index==0:
                pixels=page.images[0].image.convert("RGB")
                assert pixels.crop((60,360,480,464)).getextrema()==((0,0),(0,0),(0,0))
                assert pixels.crop((70,65,310,112)).getextrema()[0][0]<128
    assert PdfReader(BytesIO(source)).attachments["fixture.txt"]==[b"PRIVATE FIXTURE"]


def test_encryption_passwords_and_reader_permissions():
    source=privacy_sample()
    for printing,copying in ((False,True),(True,False)):
        result=encrypt_copy(source,"open-sample","owner-sample",printing,copying)
        document=PdfReader(BytesIO(result))
        assert document.is_encrypted and document.trailer["/Encrypt"]["/R"]==6
        assert document.decrypt("incorrect")==0 and document.decrypt("open-sample")==1
        assert document.decrypt("owner-sample")==2 and len(document.pages)==2
        with closing(pdfium.PdfDocument(result,password="open-sample")) as native:
            flags=pdfium.raw.FPDF_GetDocPermissions(native)
            assert bool(flags & 4)==printing and bool(flags & 16)==copying
            with closing(native[0]) as page,closing(page.get_textpage()) as text:
                assert "PUBLIC HEADER" in text.get_text_bounded()
        with pytest.raises(pdfium.PdfiumError):
            pdfium.PdfDocument(result,password="incorrect")
    with pytest.raises(ValueError):
        encrypt_copy(source,"same","same",False,False)


@pytest.mark.parametrize("regions",[[],[Redaction(7,(0,0,1,1))],[Redaction(0,(.9,0,.2,.5))]])
def test_reject_invalid_redactions(regions):
    with pytest.raises(ValueError):
        redacted_copy(privacy_sample(),regions)

def test_rotated_crop_and_multiple_regions():
    from pypdf import PdfWriter
    writer=PdfWriter(clone_from=PdfReader(BytesIO(privacy_sample())))
    writer.pages[0].rotate(90)
    writer.pages[0].cropbox.lower_left=(20,45)
    stream=BytesIO();writer.write(stream)
    clean=redacted_copy(stream.getvalue(),[Redaction(0,(0,0,.25,1)),Redaction(0,(.75,0,1,1))])
    page=PdfReader(BytesIO(clean)).pages[0]
    assert tuple(page.mediabox[2:])==(355,280)
    pixels=page.images[0].image
    assert pixels.getpixel((8,120))==pixels.getpixel((pixels.width-8,120))==(0,0,0)


def test_authenticated_privacy_endpoints():
    from fastapi.testclient import TestClient
    from azeo_document_studio.app import app,TOKEN
    client=TestClient(app)
    headers={"X-Azeo-Token":TOKEN}
    key=client.post("/api/documents",headers=headers,files={"file":("sample.pdf",privacy_sample())}).json()["id"]
    route=f"/api/documents/{key}"
    try:
        assert client.post(route+"/redacted-copy",json={"regions":[]}).status_code==403
        response=client.post(route+"/redacted-copy",headers=headers,json={"regions":[{"page":0,"rect":[0,0,.5,.5]}]})
        assert response.status_code==200 and response.headers["cache-control"]=="no-store"
        result=client.post(route+"/encrypted-copy",headers=headers,json={"user_password":"open","owner_password":"owner"})
        assert PdfReader(BytesIO(result.content)).decrypt("owner")==2
        refused=client.post(route+"/encrypted-copy",headers=headers,json={"user_password":"example","owner_password":"example"})
        assert refused.status_code==400 and "example" not in refused.text
    finally:
        client.delete(route,headers=headers)
