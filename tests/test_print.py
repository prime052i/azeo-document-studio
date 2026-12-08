from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfReader
import pytest

from azeo_document_studio.app import app, TOKEN
from azeo_document_studio.pdf_renderer import render
from azeo_document_studio.print_layout import PrintSettings, print_sheets
from print_samples import COLORS, print_pages


@pytest.mark.parametrize(("layout","range_text","expected"), [
    ("single","2,4-5",[(2,),(4,),(5,)]),
    ("two-up","3,1,2",[(3,1),(2,None)]),
    ("booklet","",[(None,1),(2,None),(None,3),(4,5)]),
    ("booklet","2-5",[(5,2),(3,4)]),
])
def test_imposed_pixels_and_sheet_order(layout,range_text,expected):
    source = print_pages()
    settings = PrintSettings("letter",layout,range_text)
    assert settings.sheets(5) == expected
    output = print_sheets(source,settings)
    assert output == print_sheets(source,settings)
    reader = PdfReader(BytesIO(output))
    assert len(reader.pages) == len(expected)
    for index, slots in enumerate(expected):
        assert tuple(map(float,reader.pages[index].mediabox[2:])) == settings.sheet_size
        with Image.open(BytesIO(render(output,index,1))) as page:
            for position, number in enumerate(slots):
                actual = page.convert("RGB").getpixel((int((position+.5)*page.width/len(slots)),page.height//2))
                assert actual == (COLORS[number-1] if number else (255,255,255))


@pytest.mark.parametrize("pages", ["0", "2-1", "1,1", "6", "1,,3", "one"])
def test_invalid_pages(pages):
    with pytest.raises(ValueError):
        PrintSettings(pages=pages).sheets(5)


def test_typeset_pdf_embeds_text_and_refuses_missing_glyphs():
    draft = "# Gain report\n\n| Tag | Value |\n|---|---|\n| CV1 | -0.82 |\n\n1. Record\n2. Review\n\n![Source](plot.png)"
    output = print_sheets(draft.encode(),PrintSettings("a4","single"),typeset=True)
    page = PdfReader(BytesIO(output)).pages[0]
    for value in ("Gain report","CV1","-0.82","1. Record","2. Review","plot.png"):
        assert value in page.extract_text()
    fonts = [f.get_object() for f in page["/Resources"]["/Font"].values()]
    assert any("/FontFile2" in f["/FontDescriptor"] for f in fonts if "/FontDescriptor" in f)
    with pytest.raises(ValueError,match="lacks a character"):
        print_sheets("🧭".encode(),PrintSettings(),typeset=True)


def test_api_print_workflow():
    client = TestClient(app)
    headers = {"X-Azeo-Token": TOKEN}
    identity = client.post("/api/documents",files={"file":("source.pdf",print_pages())},headers=headers).json()["id"]
    try:
        url = "/api/documents/"+identity+"/print"
        assert client.post(url,json={}).status_code == 403
        response = client.post(url,json={"paper":"a4","layout":"booklet","pages":"1-4"},headers=headers)
        assert response.status_code == 200 and len(PdfReader(BytesIO(response.content)).pages)==2
        assert client.post(url,json={"pages":"9"},headers=headers).status_code==400
    finally:
        client.delete("/api/documents/"+identity,headers=headers)
    result = client.post("/api/markdown/print",json={"text":"# Print check"},headers=headers)
    assert "Print check" in PdfReader(BytesIO(result.content)).pages[0].extract_text()
