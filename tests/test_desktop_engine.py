"""Exercise the same fixed adapter entry point used inside the frozen worker."""
from io import BytesIO
import json
from pathlib import Path
import runpy
from zipfile import ZipFile

from PIL import Image
import pytest

ROOT = Path(__file__).resolve().parents[1]
run_worker = runpy.run_path(str(ROOT / "apps/desktop/engine/worker.py"))["run"]


def test_desktop_adapter_roundtrip(tmp_path):
    with ZipFile(ROOT / "tests/fixtures/native-map-0.1.zip") as old:
        source = old.read("source.pdf")
    path = tmp_path / "source.pdf"
    path.write_bytes(source)
    output = tmp_path / "result"
    def run(operation, index=0):
        run_worker(["1", operation, str(path), str(output), str(index)])
        return output.read_bytes()

    assert run("inspect") == b"3"
    with Image.open(BytesIO(run("render", 1))) as page:
        assert page.format == "PNG"
    with ZipFile(BytesIO(run("export"))) as package:
        assert package.testzip() is None
        assert package.read("source.pdf") == source
        assert json.loads(package.read("document-model.json"))["pages"][0]["geometry"]["rotation"] == 90
    assert path.read_bytes() == source
    with pytest.raises(ValueError, match="Invalid page"):
        run("render", 3)


def test_desktop_adapter_protocol(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(b"%PDF")
    output = tmp_path / "result"
    for protocol, operation in [("2", "inspect"), ("1", "unknown")]:
        with pytest.raises(ValueError):
            run_worker([protocol, operation, str(source), str(output), "0"])
    assert not output.exists()


def test_viewer_session_recovers_after_rejected_query_and_stops_at_eof():
    from contextlib import closing
    import pypdfium2 as pdfium

    serve = run_worker.__globals__["serve"]
    with ZipFile(ROOT / "tests/fixtures/native-map-0.1.zip") as old:
        source = old.read("source.pdf")
    frames = BytesIO()
    with closing(pdfium.PdfDocument(source)) as doc:
        serve(doc, BytesIO(b"layer 100\nlayer 0\ntext 0\n"), frames)
        with pytest.raises(ValueError, match="frame"):
            serve(doc, BytesIO(b"x" * 65), BytesIO())
    frames.seek(0)
    assert frames.read(4) == bytes(4)
    def next_frame():
        return json.loads(frames.read(int.from_bytes(frames.read(4), "big")))
    assert next_frame()["glyphs"][0][0] == "Q"
    assert next_frame()[1] == "Café -0.82\nCafé -0.82"
    assert frames.read() == b""


def test_edit_protocol_reopens_private_copy_and_refuses_forms(tmp_path):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, DictionaryObject
    with ZipFile(ROOT / "tests/fixtures/native-map-0.1.zip") as archive:
        original = archive.read("source.pdf")
    path = tmp_path / "original.pdf"
    path.write_bytes(original)
    output = tmp_path / "edited.pdf"
    request = tmp_path / "edit.json"
    request.write_text('{"kind":"arrange","pages":[1,0]}')
    run_worker(["1","edit",str(path),str(output),str(request)])
    assert len(PdfReader(output).pages) == 2
    assert path.read_bytes() == original
    writer = PdfWriter(clone_from=PdfReader(path))
    writer.root_object[NameObject("/AcroForm")] = DictionaryObject()
    forms = tmp_path / "form.pdf"
    writer.write(forms)
    before = output.read_bytes()
    with pytest.raises(ValueError,match="read-only"):
        run_worker(["1","edit",str(forms),str(output),str(request)])
    assert output.read_bytes() == before


def test_rejected_inputs_have_distinct_content_free_statuses(tmp_path):
    from pypdf import PdfWriter
    from azeo_document_studio.native_pdf import PdfInputError

    writer = PdfWriter()
    for _ in range(101):
        writer.add_blank_page(100, 100)
    buf = BytesIO()
    writer.write(buf)
    source = tmp_path / "source.pdf"
    for operation, content, status in [("inspect-info", b"not a PDF", 9), ("inspect-info", b"%PDF-1.7\n", 11),
                                       ("inspect", buf.getvalue(), 10)]:
        source.write_bytes(content)
        with pytest.raises(PdfInputError) as error:
            run_worker(["1", operation, str(source), str(tmp_path / "output"), "0"])
        assert error.value.status == status


@pytest.mark.parametrize(("pages", "attachment_mib"), [(1020, 0), (3, 51), (5000, 0)])
def test_viewer_opens_large_pdf_and_reads_distant_pages(tmp_path, pages, attachment_mib):
    from large_pdf_sample import write_large_pdf

    source, output = tmp_path / "source.pdf", tmp_path / "info"
    write_large_pdf(source, pages, attachment_mib)
    run_worker(["1", "inspect-info", str(source), str(output), "0"])
    info = json.loads(output.read_text())
    assert info["pages"] == pages and info["export_profiles"] == []
    adapter = run_worker.__globals__
    with adapter["viewer_document"](source) as doc:
        for index in (0, pages // 2, pages - 1):
            assert json.loads(adapter["view"](doc, "pagetext", str(index))) == [f"Reader qualification page {index + 1}"]
            with Image.open(BytesIO(adapter["view"](doc, "preview", str(index)))) as image:
                assert image.format == "PNG" and image.width > 0


def test_viewer_reports_upper_bounds_and_encryption(tmp_path):
    from large_pdf_sample import write_large_pdf
    from pypdf import PdfWriter
    from azeo_document_studio.native_pdf import PdfInputError

    source, output = tmp_path / "source.pdf", tmp_path / "info"
    def rejected(status):
        with pytest.raises(PdfInputError) as error:
            run_worker(["1", "inspect-info", str(source), str(output), "0"])
        assert error.value.status == status and not output.exists()

    write_large_pdf(source, 5001)
    rejected(14)
    with source.open("r+b") as stream:
        stream.truncate(2 * 1024**3 + 1)
    rejected(13)
    for password in ("", "password"):
        writer = PdfWriter()
        writer.add_blank_page(100, 100)
        writer.encrypt(password, "owner")
        writer.write(source)
        rejected(3)
