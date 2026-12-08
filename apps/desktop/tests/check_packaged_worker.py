"""Verify the PDF engine in an unpacked native app using a synthetic legacy ZIP."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile


def check(executable: Path, layout: bool = False, ocr: bool = False, tables: bool = False, equations: bool = False, word: bool = False, excel: bool = False, slides: bool = False, office: bool = False, printing: bool = False, objects: bool = False, forms: bool = False, privacy: bool = False, signatures: bool = False, comparison: bool = False, advanced: bool = False) -> None:
    fixture = Path(__file__).resolve().parents[3] / "tests/fixtures/native-map-0.1.zip"
    with ZipFile(fixture) as old, tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "fixture.pdf"
        pdf.write_bytes(old.read("source.pdf"))
        result = Path(tmp) / "result"
        for operation in ("inspect", "render", "export"):
            subprocess.run([str(executable), "1", operation, str(pdf), str(result), "0"],
                           check=True, timeout=120, cwd=tmp)
            if operation == "inspect":
                assert result.read_bytes() == b"3"
            elif operation == "render":
                assert result.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        with ZipFile(result) as exported:
            assert exported.testzip() is None
            assert exported.read("source.pdf") == old.read("source.pdf")
            model = json.loads(exported.read("document-model.json"))
            if tables:
                table = json.loads(exported.read("table-structure.json"))["tables"][0]["fragments"][0]
                assert [c["text"] for c in table["cells"]] == ["Café", "-0.82"] * 2
            assert len(model["pages"]) == 3 and model["schema_version"] == "1.0.0"
        if layout:
            subprocess.run([str(executable), "1", "export-layout", str(pdf), str(result), "0"],
                           check=True, timeout=120, cwd=tmp)
            with ZipFile(result) as exported:
                model = json.loads(exported.read("native-layout.json"))
                assert model["pages"][0]["method"] == "source_order"
                text = exported.read(model["markdown_path"]).decode()
                page = model["pages"][1]
                assert [text[slice(*block["markdown_range"])] for block in page["blocks"]] == ["Café -0.82"] * 2
            print("Packaged layout export preserved rotated-page fallback and repeated source text")
        request = Path(tmp) / "edit.json"
        request.write_text('{"kind":"arrange","pages":[1,0]}', encoding="utf-8")
        subprocess.run([str(executable), "1", "edit", str(pdf), str(result), str(request)],
                       check=True, timeout=120, cwd=tmp)
        from pypdf import PdfReader
        reader = PdfReader(result)
        assert len(reader.pages) == 2 and "Café" in reader.pages[0].extract_text()
        assert pdf.read_bytes() == old.read("source.pdf")
        if excel:
            from openpyxl import load_workbook
            for operation in ("excel-us","excel-de"):
                subprocess.run([str(executable),"1",operation,str(pdf),str(result),"0"],check=True,timeout=120,cwd=tmp)
                with result.open("rb") as stream:
                    book=load_workbook(stream)
                assert book["Table 1"]["B1"].value==(-0.82 if operation=="excel-us" else "-0.82")
                assert "Table images" in book.sheetnames
        if word:
            from docx import Document
            for profile in ("word-fixed","word-semantic"):
                subprocess.run([str(executable),"1",profile,str(pdf),str(result),"0"],check=True,timeout=120,cwd=tmp)
                doc = Document(result)
                if profile=="word-fixed":
                    assert len(doc.sections)==3
                else:
                    assert doc.tables[0].cell(0,1).text=="-0.82"
                with ZipFile(result) as word_file:
                    assert word_file.read("customXml/azeo-source-map.xml")
        if advanced:
            sys.path.insert(0, str(fixture.parents[1]))
            from advanced_pdf_samples import drawn, layered, xfa_fixture
            from azeo_document_studio.pdf_renderer import render
            from reportlab.pdfbase import pdfmetrics
            def run_worker(operation, parameter):
                subprocess.run([str(executable), "1", operation, str(pdf), str(result), str(parameter)], check=True, timeout=120)
                return result.read_bytes()
            pdf.write_bytes(drawn())
            items = json.loads(run_worker("objects", "0"))
            rect = next(i for i in items if i["kind"] == "rectangle")
            request.write_text(json.dumps({"kind":"rectangle-object","page":0,"object_id":rect["id"],"rect":[.2,.6,.5,.8]}))
            assert render(run_worker("edit", request),0) == render(drawn(rectangle=(60,80,90,80)),0)
            text = next(i for i in items if i["text"] == "Old line")
            request.write_text(json.dumps({"kind":"reflow-object","page":0,"object_id":text["id"],"text":"Alpha Beta Gamma","rect":[.1,.1,.35,.23]}))
            y = 360 - pdfmetrics.getAscentDescent("Helvetica",12)[0]
            assert render(run_worker("edit", request),0) == render(drawn([("Alpha Beta",30,y),("Gamma",30,y-14.4)]),0)
            pdf.write_bytes(layered())
            [layer] = json.loads(run_worker("catalog", "0"))["layers"]
            request.write_text(json.dumps({"kind":"layer","layer_id":layer["id"],"visible":False}))
            pdf.write_bytes(run_worker("edit", request))
            assert not json.loads(run_worker("catalog","0"))["layers"][0]["visible"]
            pdf.write_bytes(xfa_fixture())
            assert json.loads(run_worker("catalog", "0"))["xfa"]
            print("Packaged worker matched reflow and vector reference pixels, changed layer visibility and identified XFA")
        if comparison:
            sys.path.insert(0, str(fixture.parents[1]))
            from compare_samples import pages
            pdf.write_bytes(pages(("First", False), ("Last", False)))
            revised = Path(tmp) / "revised.pdf"
            revised.write_bytes(pages(("Added", False), ("First", False), ("Last", True)))
            subprocess.run([str(executable), "1", "compare", str(pdf), str(result), str(revised)], check=True, timeout=120)
            rows = json.loads(result.read_bytes())
            assert [r["status"] for r in rows] == ["added", "unchanged", "changed"]
            assert rows[2]["visual_changed"] and not rows[2]["text_changed"]
            print("Packaged worker aligned the page insertion and isolated the visual change")
        if signatures:
            sys.path.insert(0, str(fixture.parents[1]))
            from privacy_samples import privacy_sample
            from signature_samples import signature_material
            identity, root, _, revoked = signature_material()
            source = privacy_sample()
            pdf.write_bytes(source)
            for name, content in [("fixture.p12", identity), ("root.der", root), ("revoked.crl", revoked)]:
                (Path(tmp) / name).write_bytes(content)
            subprocess.run([str(executable), "1", "sign-copy", str(pdf), "signed.pdf", "fixture.p12"],
                           cwd=tmp, input=b"fixture-password", check=True, timeout=120)
            assert (Path(tmp) / "signed.pdf").read_bytes().startswith(source)
            subprocess.run([str(executable), "1", "verify-signatures", "signed.pdf", str(result), "root.der", "revoked.crl"],
                           cwd=tmp, check=True, timeout=120)
            [report] = json.loads(result.read_bytes())
            assert report["signature_valid"] and report["revocation"] == "revoked" and report["trust"] == "untrusted"
            print("Packaged worker signed a separate copy and detected the revoked fixture certificate")
        if privacy:
            sys.path.insert(0,str(fixture.parents[1]))
            from privacy_samples import privacy_sample
            pdf.write_bytes(privacy_sample())
            for spec in ({"kind":"redact","regions":[{"page":0,"rect":[.1,.45,.8,.58]}]},
                         {"kind":"encrypt","user_password":"open-sample","owner_password":"owner-sample","allow_print":False,"allow_copy":True}):
                subprocess.run([str(executable),"1","privacy-copy",str(pdf),str(result),"0"],
                               input=json.dumps(spec).encode(),check=True,timeout=120)
                copy=PdfReader(result)
                if spec["kind"]=="encrypt":
                    assert copy.is_encrypted and copy.decrypt("open-sample")==1
                else:
                    assert not copy.attachments and not copy.pages[0].extract_text().strip()
        if forms:
            sys.path.insert(0,str(fixture.parents[1]))
            from form_samples import form_pages
            pdf.write_bytes(form_pages())
            subprocess.run([str(executable),"1","fields",str(pdf),str(result),"0"],check=True,timeout=120)
            assert [f["name"] for f in json.loads(result.read_bytes())]==["Unit","Area"]
            request.write_text(json.dumps({"kind":"form","values":{"Unit":"Pump 04"},"flatten":True}))
            subprocess.run([str(executable),"1","edit",str(pdf),str(result),str(request)],check=True,timeout=120)
            copy=PdfReader(result)
            assert "/AcroForm" not in copy.root_object and "Pump 04" in copy.pages[0].extract_text()
        if objects:
            from contextlib import closing
            import pypdfium2 as pdfium
            sys.path.insert(0, str(fixture.parents[1]))
            from object_samples import object_pages
            pdf.write_bytes(object_pages())
            subprocess.run([str(executable),"1","objects",str(pdf),str(result),"0"],check=True,timeout=120)
            items = json.loads(result.read_bytes())
            assert [item["kind"] for item in items]==["text","text","image","image"]
            request.write_text(json.dumps({"kind":"text-object","page":0,"object_id":items[1]["id"],"text":"INPUT 04"}))
            subprocess.run([str(executable),"1","edit",str(pdf),str(result),str(request)],check=True,timeout=120)
            with closing(pdfium.PdfDocument(result.read_bytes())) as book, closing(book[0]) as page, closing(page.get_textpage()) as layer:
                assert layer.get_text_bounded().splitlines()[:2]==["CHANNEL 08","INPUT 04"]
        if printing:
            from pypdf import PdfReader
            source = Path(tmp)/"report.md"
            source.write_text("# Frozen report\n\n| Tag | Value |\n|---|---|\n| CV1 | -0.82 |")
            settings = json.dumps({"paper":"letter","layout":"booklet","pages":""})
            subprocess.run([str(executable),"1","print-markdown",str(source),str(result),settings],check=True,timeout=120)
            pages = PdfReader(result).pages
            assert len(pages)==2 and "-0.82" in pages[0].extract_text()
        if office:
            sys.path.insert(0, str(fixture.parents[1]))
            from interchange_samples import office_fixture
            for ext in ("docx", "xlsx", "pptx"):
                source = Path(tmp)/("office."+ext)
                source.write_bytes(office_fixture(ext))
                draft = Path(tmp)/"draft.md"
                subprocess.run([str(executable),"1","import-"+ext,str(source),str(draft),"0"], check=True,timeout=120)
                assert "Text import." in draft.read_text()
                subprocess.run([str(executable),"1","publish-epub",str(draft),str(result),"0"], check=True,timeout=120)
                with ZipFile(result) as book:
                    assert b"Text import." in book.read("EPUB/document.xhtml")
        if slides:
            sys.path.insert(0, str(fixture.parents[1]))
            from slide_samples import slide_pages
            from pptx import Presentation
            pdf.write_bytes(slide_pages())
            subprocess.run([str(executable),"1","powerpoint",str(pdf),str(result),"0"],check=True,timeout=120,cwd=tmp)
            assert Presentation(result).slides[0].shapes[1].text=="Calibration report"
        if equations:
            sys.path.insert(0, str(fixture.parents[1]))
            from equation_samples import equation_pages
            pdf.write_bytes(equation_pages())
            subprocess.run([str(executable), "1", "export", str(pdf), str(result), "0"],
                           check=True, timeout=120, cwd=tmp)
            with ZipFile(result) as package:
                first, second = json.loads(package.read("equations.json"))["pages"]
                assert first["regions"][0]["latex"] == "E=mc^{2}"
                assert second["regions"][0]["latex"] is None and package.read(second["regions"][0]["path"])
        if ocr:
            sys.path.insert(0, str(fixture.parents[1]))
            from ocr_samples import LABELS, scan
            for code, label in LABELS.items():
                source = scan(label)
                pdf.write_bytes(source)
                request.write_text(json.dumps({"kind":"ocr", "language":code}))
                subprocess.run([str(executable), "1", "edit", str(pdf), str(result), str(request)],
                               check=True, timeout=120, cwd=tmp)
                form = PdfReader(result).pages[0]["/Resources"]["/XObject"]["/AzeoOCR"]
                words = json.loads(form["/AzeoOCREvidence"].get_data())["words"]
                assert " ".join(w["text"] for w in words) == label
                assert pdf.read_bytes() == source
            print("Frozen OCR recognized all three language fixtures with matching embedded evidence")
    print("Packaged worker passed inspection, rendering, mapped ZIP export and edited-copy reopen")


def check_large_viewer(engine: Path) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests"))
    from large_pdf_sample import write_large_pdf
    from PIL import Image

    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "viewer.pdf"
        info = Path(directory) / "info.json"
        inspect = [str(engine), "1", "inspect-info", str(source), str(info), "0"]
        for pages, attachment in ((1020, 0), (1020, 64), (5000, 64)):
            write_large_pdf(source, pages, attachment)
            subprocess.run(inspect, check=True, timeout=120)
            assert json.loads(info.read_text())["pages"] == pages
            indices = [0, pages // 2 - 1, pages - 1]
            requests = "".join(f"preview {i}\npagetext {i}\n" for i in indices).encode("ascii")
            viewer = subprocess.run([str(engine), "1", "viewer", str(source)], input=requests,
                                    stdout=subprocess.PIPE, check=True, timeout=120)
            frames = BytesIO(viewer.stdout)
            for i in indices:
                png = frames.read(int.from_bytes(frames.read(4), "big"))
                with Image.open(BytesIO(png)) as image:
                    assert image.format == "PNG"
                    image.verify()
                text = frames.read(int.from_bytes(frames.read(4), "big"))
                assert json.loads(text) == [f"Reader qualification page {i + 1}"]
            assert not frames.read()
            print(f"Opened {pages} pages ({source.stat().st_size} bytes), verified first, middle and final pages")
        write_large_pdf(source, 5001)
        assert subprocess.run(inspect, timeout=120).returncode == 14
        print("5,001 pages rejected at the viewer boundary")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), "--layout" in sys.argv[2:], "--ocr" in sys.argv[2:], "--tables" in sys.argv[2:], "--equations" in sys.argv[2:], "--word" in sys.argv[2:], "--excel" in sys.argv[2:], "--slides" in sys.argv[2:], "--office" in sys.argv[2:], "--print" in sys.argv[2:], "--objects" in sys.argv[2:], "--forms" in sys.argv[2:], "--privacy" in sys.argv[2:], "--signatures" in sys.argv[2:], "--compare" in sys.argv[2:], "--advanced" in sys.argv[2:])
    if "--large-pdf" in sys.argv[2:]:
        check_large_viewer(Path(sys.argv[1]).resolve())
