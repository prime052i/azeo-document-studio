from datetime import date, datetime
from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient
from lxml import etree
from openpyxl import load_workbook
from PIL import Image
import pytest

from azeo_document_studio import core
from azeo_document_studio.app import TOKEN, app
from azeo_document_studio.excel_values import parse
from table_samples import measurement_tables


@pytest.mark.parametrize("locale,raw,expected,unit",[
    ("en-US","1,234.50 kPa",1234.5,"kPa"), ("de-DE","1.234,50 kPa",1234.5,"kPa"),
    ("en-US","−1.25E-03 V",-0.00125,"V"), ("de-DE","−1,25E-03 V",-0.00125,"V"),
    ("en-US","+12.50%",0.125,"%"), ("de-DE","12,50 %",0.125,"%"),
    ("en-US","02/03/2024",date(2024,2,3),""), ("de-DE","03.02.2024",date(2024,2,3),""),
    ("de-DE","2024-02-29",date(2024,2,29),""),
])
def test_typed_locale_policy(locale,raw,expected,unit):
    value=parse(raw,locale)
    assert value.value==expected and value.unit==unit
    assert value.kind==("date" if isinstance(expected,date) else "number")


@pytest.mark.parametrize("raw",["-0.00","0007","1,00.3","1234567890123456","1e999","1e-308",
                                "=2+2","+cmd","@name","=HYPERLINK(A1)","2000-02-30"," 1.00","1700-01-10"])
def test_ambiguous_and_executable_looking_values_remain_literal(raw):
    value=parse(raw,"en-US")
    assert (value.kind,value.value)==("text",raw)


def test_typed_workbook_source_cells_units_images_and_blank():
    source=measurement_tables()
    payload,ext=core.convert(source,"xlsx","typed-en-US")
    assert ext=="xlsx"
    book=load_workbook(BytesIO(payload))
    sheet=book["Table 1"]
    assert sheet["B3"].value==-0.0012 and sheet["B3"].data_type=="n"
    assert sheet["B7"].value==2.5 and sheet["B7"].number_format.startswith("+0.000;")
    assert sheet["A3"].value=="0007" and sheet["A3"].data_type=="s"
    assert sheet["B4"].value=="-0.00" and sheet["D4"].data_type=="s"
    evidence=list(book["Cell evidence"].values)[1:]
    assert len(evidence)==24
    row=next(r for r in evidence if r[1]=="B3")
    assert row[:10]==("Table 1","B3",1,"p1-table1",3,2,1,1,"-1.20E-03","number")
    assert row[12:]==(104,331,204,365)
    assert any(r[1]=="D8" and r[9]=="blank" for r in evidence)
    assert len(book["Table images"]._images)==2 and "en-US" in book.properties.description
    with ZipFile(BytesIO(payload)) as archive:
        for path in archive.namelist():
            if path.startswith("xl/worksheets/sheet") and path.endswith(".xml"):
                assert not etree.fromstring(archive.read(path)).xpath('//*[local-name()="f"]')
        with Image.open(BytesIO(archive.read("xl/media/image1.png"))) as saved, Image.open(BytesIO(core.render(source,0))) as page:
            expected=page.crop((51,436,561,578))
            assert saved.size==expected.size and saved.tobytes()==expected.tobytes()


def test_actual_german_typed_export_endpoint():
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle
    stream=BytesIO()
    canvas=Canvas(stream,pagesize=(400,220),invariant=True)
    rows=[["Messwert","Datum"],["1.234,50 kPa","03.02.2024"],["=2+2","0007"]]
    table=Table(rows,colWidths=[110,110],rowHeights=[26]*3)
    table.setStyle(TableStyle([("GRID",(0,0),(-1,-1),1,colors.black)]))
    table.wrapOn(canvas,300,200)
    table.drawOn(canvas,40,100)
    canvas.save()
    with TestClient(app,headers={"X-Azeo-Token":TOKEN}) as client:
        doc=client.post("/api/documents",files={"file":("data.pdf",stream.getvalue())}).json()["id"]
        try:
            result=client.get(f"/api/documents/{doc}/export/xlsx?mode=typed-de-DE")
            assert result.status_code==200
        finally:
            client.delete(f"/api/documents/{doc}")
    book=load_workbook(BytesIO(result.content))
    sheet=book["Table 1"]
    assert sheet["A2"].value==1234.5 and sheet["A2"].number_format.endswith('"kPa"')
    assert sheet["B2"].value==datetime(2024,2,3) and sheet["A3"].data_type=="s" and sheet["B3"].value=="0007"
    assert any(r[8]=="1.234,50 kPa" and r[10]=="kPa" for r in book["Cell evidence"].values)
