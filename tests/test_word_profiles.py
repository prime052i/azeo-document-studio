from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

from docx import Document
from lxml import etree
from pypdf import PdfWriter
import pytest

from azeo_document_studio import core
from word_samples import word_pages


def test_fixed_word_sections_images_and_source_bookmarks():
    source = word_pages()
    blob, ext = core.convert(source,"docx","fixed")
    assert ext=="docx"
    doc = Document(BytesIO(blob))
    assert [(round(s.page_width.pt),round(s.page_height.pt)) for s in doc.sections] == [(420,500),(420,400),(200,320)]
    with ZipFile(BytesIO(blob)) as archive:
        mapped = etree.fromstring(archive.read("customXml/azeo-source-map.xml"))
        xml = etree.fromstring(archive.read("word/document.xml"))
        assert mapped.get("sha256")==sha256(source).hexdigest() and len(mapped)==3
        assert len(xml.xpath('//*[local-name()="anchor"]'))==3
        assert len(xml.xpath('//*[local-name()="positionV" and @relativeFrom="page"]'))==3
        refs = xml.xpath('//*[local-name()="bookmarkStart"]/@*[local-name()="name"]')
        assert refs==[block.get("bookmark") for block in mapped]
        image_hashes = {sha256(archive.read(name)).digest() for name in archive.namelist() if name.startswith("word/media/")}
        assert image_hashes=={sha256(core.render(source,i)).digest() for i in range(3)}


def test_semantic_word_editable_content_merges_and_source_mapping():
    source = word_pages()
    docx,_=core.convert(source,"docx","semantic")
    doc = Document(BytesIO(docx))
    headings = [p.text for p in doc.paragraphs if p.style.name=="Heading 1"]
    assert headings==["Pressure report"]
    assert any(p.text=="The measured pressure\nwas -1.25 kPa." for p in doc.paragraphs)
    assert len(doc.inline_shapes)==3 and len(doc.tables)==1
    table=doc.tables[0]
    assert table.cell(2,0).text=="0007" and table.cell(3,0)._tc is table.cell(2,0)._tc
    assert table.cell(2,1).text=="-1.20E-03"
    assert not any("-1.20E-03" in p.text for p in doc.paragraphs)
    assert table.cell(0,0)._tc.grid_span==4
    with ZipFile(BytesIO(docx)) as archive:
        mapped=etree.fromstring(archive.read("customXml/azeo-source-map.xml"))
        assert [b.get("source") for b in mapped if b.get("kind")=="page_image"]==["p1","p2","p3"]
        assert any(b.get("kind")=="table" for b in mapped)
        xml=etree.fromstring(archive.read("word/document.xml"))
        first = mapped.xpath("block[@source='p1-line3']")[0].get("bookmark")
        starts=xml.xpath('//*[local-name()="bookmarkStart" and @*[local-name()="name"]=$name]',name=first)
        assert "".join(starts[0].getnext().itertext())=="was -1.25 kPa."


def test_fixed_word_out_of_range_dimensions():
    writer=PdfWriter()
    writer.add_blank_page(1700,100)
    stream=BytesIO()
    writer.write(stream)
    with pytest.raises(ValueError, match="dimensions"):
        core.convert(stream.getvalue(),"docx","fixed")



def test_semantic_word_math_and_mixed_page_figure():
    from equation_samples import equation_pages
    result,_ = core.convert(equation_pages(),"docx","semantic")
    with ZipFile(BytesIO(result)) as archive:
        xml = etree.fromstring(archive.read("word/document.xml"))
        assert len(xml.xpath('//*[local-name()="oMath"]'))==4
        mapped = etree.fromstring(archive.read("customXml/azeo-source-map.xml"))
        assert len(mapped.xpath('block[@kind="equation"]'))==4
        assert len(mapped.xpath('block[@kind="figure" and @page="2"]'))==1
