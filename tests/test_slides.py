from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient
from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Pt
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio import core
from azeo_document_studio.app import TOKEN, app
from slide_samples import slide_pages


def test_editable_geometry_text_paint_order_and_evidence():
    source=slide_pages()
    payload,ext=core.convert(source,"pptx","reconstruct")
    assert ext=="pptx"
    deck=Presentation(BytesIO(payload))
    assert (deck.slide_width.pt,deck.slide_height.pt)==(720,405)
    shapes=deck.slides[0].shapes
    assert [s.shape_type for s in shapes]==[MSO_SHAPE_TYPE.AUTO_SHAPE,MSO_SHAPE_TYPE.TEXT_BOX,
                                             MSO_SHAPE_TYPE.AUTO_SHAPE,MSO_SHAPE_TYPE.LINE,MSO_SHAPE_TYPE.TEXT_BOX]
    assert shapes[1].text=="Calibration report" and shapes[1].text_frame.paragraphs[0].runs[0].font.bold
    assert (shapes[2].left.pt,shapes[2].top.pt,shapes[2].width.pt,shapes[2].height.pt)==(35,165,165,145)
    assert shapes[2].fill.fore_color.rgb==(217,140,51)
    assert (shapes[3].begin_x.pt,shapes[3].begin_y.pt,shapes[3].end_x.pt,shapes[3].end_y.pt)==(235,285,310,200)
    assert shapes[4].text=="Gain -0.82"
    fallback=deck.slides[1].shapes[0]
    assert fallback.shape_type==MSO_SHAPE_TYPE.PICTURE and (fallback.left.pt,fallback.width.pt)==(157.5,405)
    assert "page image" in deck.slides[1].notes_slide.notes_text_frame.text or "unsupported" in deck.slides[1].notes_slide.notes_text_frame.text
    with ZipFile(BytesIO(payload)) as archive:
        xml=etree.fromstring(archive.read("customXml/azeo-slide-map.xml"))
        assert xml.get("source_sha256")==sha256(source).hexdigest()
        assert [entry.get("mode") for entry in xml]==["editable","page_image"]
        assert [int(n.get("id")) for n in xml[0]]==[s.shape_id for s in shapes]
        for i,entry in enumerate(xml):
            assert archive.read(entry.get("image").lstrip("/"))==core.render(source,i)
    shapes[1].text="Edited title"
    shapes[2].left=Pt(100)
    stream=BytesIO()
    deck.save(stream)
    updated=Presentation(stream).slides[0].shapes
    assert updated[1].text=="Edited title" and updated[2].left.pt==100


def test_hidden_text_and_clipping_force_visual_fallback():
    stream=BytesIO()
    c=Canvas(stream,pagesize=(300,200),invariant=True)
    c.drawString(15,150,"Visible")
    text=c.beginText(12,65)
    text.setTextRenderMode(3)
    text.textOut("Hidden string")
    c.drawText(text)
    c.showPage()
    path=c.beginPath()
    path.rect(30,40,40,30)
    c.clipPath(path)
    c.drawString(20,52,"Clipped string")
    c.showPage()
    c.save()
    data=core.convert(stream.getvalue(),"pptx","reconstruct")[0]
    deck=Presentation(BytesIO(data))
    assert all(len(s.shapes)==1 and s.shapes[0].shape_type==MSO_SHAPE_TYPE.PICTURE for s in deck.slides)
    assert all("Hidden string" not in s.notes_slide.notes_text_frame.text for s in deck.slides)


def test_reconstruct_endpoint_rotated_page():
    writer=PdfWriter(clone_from=PdfReader(BytesIO(slide_pages())))
    writer.pages[0].rotate(90)
    source=BytesIO()
    writer.write(source)
    with TestClient(app,headers={"X-Azeo-Token":TOKEN}) as client:
        doc=client.post("/api/documents",files={"file":("slides.pdf",source.getvalue())}).json()["id"]
        try:
            response=client.get(f"/api/documents/{doc}/export/pptx?mode=reconstruct")
            assert response.status_code==200
        finally:
            client.delete(f"/api/documents/{doc}")
    deck=Presentation(BytesIO(response.content))
    assert (deck.slide_width.pt,deck.slide_height.pt)==(405,720)
    assert deck.slides[0].shapes[0].shape_type==MSO_SHAPE_TYPE.PICTURE
