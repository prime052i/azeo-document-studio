from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

from fastapi.testclient import TestClient
from lxml import etree
import pytest

from azeo_document_studio.app import app, TOKEN
from azeo_document_studio.markdown_publish import publish_markdown, XHTML
from azeo_document_studio.office_import import import_office


from interchange_samples import office_fixture


@pytest.mark.parametrize("ext", ["docx", "xlsx", "pptx"])
def test_import_and_publish(ext):
    original = office_fixture(ext)
    draft = import_office(original, ext)
    assert draft.source_format == ext
    with ZipFile(BytesIO(publish_markdown(draft.text, "epub"))) as book:
        assert book.infolist()[0].filename == "mimetype"
        assert book.infolist()[0].compress_type == ZIP_STORED
        assert book.read("mimetype") == b"application/epub+zip"
        content = etree.fromstring(book.read("EPUB/document.xhtml"))
        nav = etree.fromstring(book.read("EPUB/nav.xhtml"))
        titles = nav.xpath("//*[local-name()='a']/@href")
        anchors = content.xpath("//@id")
        assert all(href.partition("#")[2] in anchors for href in titles)
        assert not content.xpath("//*[local-name()='a' or local-name()='img']")
        text = "".join(content.itertext())
        if ext == "docx":
            assert content.find(".//{%s}h1" % XHTML).text == "Calibration review"
            for value in ("[reference](file.txt) & gain -0.82", "12 kPa", "External references"):
                assert value in text
        elif ext == "xlsx":
            assert text.index("First", text.index("First")+1) < text.index("Last")
            for value in ("D7", "=1+2", "Cached value: (unavailable)", "-0.82", "0014"):
                assert value in text
        else:
            assert text.index("Slide B") < text.index("Notes B") < text.index("Slide A")
            assert "Notes A" in text


def rewrite(raw, name, value):
    out = BytesIO()
    with ZipFile(BytesIO(raw)) as before, ZipFile(out, "w", ZIP_DEFLATED) as after:
        for item in before.infolist():
            if item.filename != name:
                after.writestr(item, before.read(item))
        after.writestr(name, value)
    return out.getvalue()


def test_inert_package_and_type_checks():
    original = office_fixture("docx")
    with pytest.raises(ValueError, match="does not match"):
        import_office(original, "xlsx")
    for name, payload, message in (
        ("word/embeddings/object.bin", b"inert sample", "embedded objects"),
        ("unused/../data.txt", b"unused", "package entry"),
        ("word/document.xml", b"<!DOCTYPE document><document/>", "document type"),
    ):
        with pytest.raises(ValueError, match=message):
            import_office(rewrite(original, name, payload), "docx")
    with pytest.raises(ValueError, match="Malformed"):
        import_office(b"unrecognized", "docx")


def test_external_markdown_is_inert():
    draft = "# Test\n\n[Read](https://example.invalid) ![Diagram](plot.png)\n\n<b>literal</b>\n\n| A | B |\n|---|---|\n| 1 | 2 |"
    html = etree.HTML(publish_markdown(draft, "html"))
    assert len(html.xpath("//table/tr|//table/tbody/tr")) == 1
    assert not html.xpath("//img|//a|//script|//b")
    assert "https://example.invalid" in "".join(html.itertext())
    assert "[Image: Diagram" in "".join(html.itertext())
    with pytest.raises(ValueError, match="limit"):
        publish_markdown("x"*200_001, "epub")


def test_interchange_routes():
    client = TestClient(app)
    headers = {"X-Azeo-Token": TOKEN}
    files = {"file": ("report.docx", office_fixture("docx"))}
    assert client.post("/api/office/import", files=files).status_code == 403
    response = client.post("/api/office/import", files=files, headers=headers)
    assert response.status_code == 200
    for fmt in ("html", "epub"):
        export = client.post("/api/markdown/publish/"+fmt, json={"text": response.json()["text"]}, headers=headers)
        assert export.status_code == 200 and "attachment" in export.headers["content-disposition"]
    broken = client.post("/api/office/import", files={"file": ("no.docx", b"no")}, headers=headers)
    assert broken.status_code == 400
