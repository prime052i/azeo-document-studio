from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

from docx import Document
from fastapi.testclient import TestClient
from lxml import etree
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio import core
from azeo_document_studio.app import TOKEN, app
from equation_samples import equation_pages

EXPECTED = ["E=mc^{2}","v_{0}^{12}=4",r"y=\frac{7}{9}",r"\pi =2", None]
M = {"m":"http://schemas.openxmlformats.org/officeDocument/2006/math"}


def test_native_latex_source_map_and_crop_pixels():
    source = equation_pages()
    with ZipFile(BytesIO(core.convert(source, "md")[0])) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        record = json.loads(archive.read(manifest["equations"]))
        from pathlib import Path
        from jsonschema import Draft202012Validator
        schema = Path(__file__).resolve().parents[1]/"docs/schemas/equations-1.0.0.json"
        Draft202012Validator(json.loads(schema.read_text())).validate(record)
        md = archive.read(record["markdown_path"]).decode()
        assert archive.read("source.pdf") == source and record["source_sha256"] == sha256(source).hexdigest()
        assert [eq["latex"] for eq in record["pages"][0]["regions"]] == EXPECTED
        assert "Unsupported" in record["pages"][0]["regions"][-1]["review"]
        scan = record["pages"][1]["regions"][0]
        assert scan["latex"] is None and scan["caption_line_id"] == "p2-line1"
        for page in record["pages"]:
            with Image.open(BytesIO(core.render(source,page["page"]-1))) as raster:
                for eq in page["regions"]:
                    payload = archive.read(eq["path"])
                    assert eq["sha256"] == sha256(payload).hexdigest()
                    if eq["latex"]:
                        assert md[slice(*eq["markdown_range"])] == eq["latex"]
                    with Image.open(BytesIO(payload)) as saved, raster.crop(eq["pixel_rect"]) as expected:
                        assert saved.size == expected.size and saved.tobytes() == expected.tobytes()


def test_word_formula_review_endpoint_and_omml():
    with TestClient(app,headers={"X-Azeo-Token":TOKEN}) as client:
        source = equation_pages()
        doc = client.post("/api/documents",files={"file":("science.pdf",source)}).json()["id"]
        try:
            response = client.get(f"/api/documents/{doc}/export/docx?mode=equations")
            assert response.status_code == 200
        finally:
            client.delete(f"/api/documents/{doc}")
    word = Document(BytesIO(response.content))
    assert len(word.inline_shapes)==6 and sha256(source).hexdigest() in word.core_properties.comments
    with ZipFile(BytesIO(response.content)) as archive:
        xml = etree.fromstring(archive.read("word/document.xml"))
        formulas = xml.xpath("//m:oMath",namespaces=M)
        assert len(formulas)==4
        def values(node,path):
            return node.xpath(path,namespaces=M)
        assert values(formulas[0],"m:sSup/m:e//m:t/text()") == ["c"]
        assert values(formulas[0],"m:sSup/m:sup//m:t/text()") == ["2"]
        assert values(formulas[1],"m:sSubSup/m:sub//m:t/text()") == ["0"]
        assert values(formulas[1],"m:sSubSup/m:sup//m:t/text()") == ["12"]
        assert values(formulas[2],"m:f/m:num//m:t/text()") == ["7"]
        assert values(formulas[2],"m:f/m:den//m:t/text()") == ["9"]
        assert "".join(values(formulas[3],".//m:t/text()")) == "π=2"


def test_unresolved_document_text_never_becomes_executable_tex():
    stream = BytesIO()
    c = Canvas(stream,pagesize=(400,200),invariant=True)
    c.drawString(25,100,r"x = \input{file}")
    c.save()
    source = stream.getvalue()
    p = core.extract_document(source,include_equations=True).pages[0]
    assert len(p.equations)==1 and p.equations[0].latex() is None
    writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    writer.pages[0].rotate(90)
    out=BytesIO()
    writer.write(out)
    with ZipFile(BytesIO(core.convert(out.getvalue(),"md")[0])) as archive:
        page = json.loads(archive.read("equations.json"))["pages"][0]
        assert not page["regions"] and "rotation" in page["warnings"][0]
        assert archive.read(page["page_image"]).startswith(b"\x89PNG")


def test_clipped_formula_and_bounded_gallery_fallback(monkeypatch):
    from pypdf.generic import RectangleObject
    from azeo_document_studio import equation_export
    source = equation_pages()
    writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    writer.pages[0].cropbox = RectangleObject((46,0,350,420))
    changed = BytesIO()
    writer.write(changed)
    page = core.extract_document(changed.getvalue(),include_equations=True).pages[0]
    assert page.equations[0].latex() is None and "displayed crop" in page.equations[0].review
    monkeypatch.setattr(equation_export,"MAX_EQUATIONS",1)
    with ZipFile(BytesIO(core.convert(source,"md")[0])) as z:
        model = json.loads(z.read("equations.json"))
        assert len(model["pages"][0]["regions"]) == 1
        assert "budget" in model["pages"][0]["warnings"][0]
        assert z.read("source.pdf")==source
