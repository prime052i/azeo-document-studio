"""Run the opt-in smoke executable on a machine with a desktop session."""
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

DESKTOP = Path(__file__).resolve().parents[1]
REPO = DESKTOP.parents[1]


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="azeo-native-smoke-") as folder:
        work = Path(folder)
        pdf = work / "Calibration.pdf"
        menus = "--menus" in sys.argv[2:]
        if menus:
            pdf = work / "Menu sample.pdf"
        diagnostic = "--bad-pdf" in sys.argv[2:]
        notes = work / ("Diagnostic fixture.md" if diagnostic else "Review.md")
        original = ("# Review\r\n\r\nCheck the **native** table on page two.\r\n\r\n"
                    "| Phase | Value |\r\n| --- | --- |\r\n| Estimate | 2 |\r\n\r\n"
                    "$x^2$ and ![Plot](plot.png)\r\n\r\n"
                    "![Remote](https://example.invalid/remote.png)\r\n\r\n"
                    "<script>window.unsafeMarkdown = true</script>\r\n").encode()
        notes.write_bytes(original)
        Image.new("RGB", (7, 4), (30, 60, 90)).save(work / "plot.png")
        with ZipFile(REPO / "tests" / "fixtures" / "native-map-0.1.zip") as archive:
            reader = PdfReader(BytesIO(archive.read("source.pdf")))
            writer = PdfWriter()
            writer.append_pages_from_reader(reader)
            writer.add_outline_item("Measurements", 1)
            writer.write(pdf)
        focus = "--focus-view" in sys.argv[2:]
        if focus:
            pdf = work / "Workspace sample.pdf"
            canvas = Canvas(str(pdf), pagesize=(510, 640), invariant=True)
            for page, title in enumerate(("Reading conditions", "Observer notes", "Results"), 1):
                canvas.setFillColorRGB(.16,.19,.22)
                canvas.setFont("Helvetica", 11)
                canvas.drawString(46, 583, "DOCUMENT LEGIBILITY STUDY")
                canvas.setFont("Helvetica-Bold", 28)
                canvas.drawString(45, 523, title)
                canvas.setFont("Helvetica", 13)
                canvas.drawString(46, 490, "A comparison of three page layouts at the same window size.")
                canvas.line(46, 465, 464, 465)
                for row, (label, value) in enumerate((("Sample 01", "Single column"), ("Sample 02", "Two columns"), ("Sample 03", "Full-width figure"))):
                    y = 422 - row * 49
                    canvas.setFont("Helvetica-Bold", 12)
                    canvas.drawString(46, y, label)
                    canvas.setFont("Helvetica", 12)
                    canvas.drawString(180, y, value)
                canvas.drawRightString(464, 43, f"{page} / 3")
                canvas.showPage()
            canvas.save()
        large = "--large-pdf" in sys.argv[2:]
        if large:
            sys.path.insert(0, str(REPO / "tests"))
            from large_pdf_sample import write_large_pdf
            pdf = work / "Large viewer sample.pdf"
            write_large_pdf(pdf, 5000, 64)
        benchmark = "--benchmark" in sys.argv[2:]
        if benchmark:
            pdf = work / "100 pages.pdf"
            canvas = Canvas(str(pdf), pagesize=(612, 792), invariant=True)
            for i in range(100):
                canvas.drawString(72, 720, f"Navigation benchmark page {i+1}")
                canvas.showPage()
            canvas.save()
        layout_run = "--layout" in sys.argv[2:]
        if layout_run:
            pdf = work / "Layout study.pdf"
            canvas = Canvas(str(pdf), pagesize=(420, 360), invariant=True)
            for row in range(3):
                canvas.drawString(244, 280 - row * 32, f"Channel {row+1}")
                canvas.drawString(28, 280 - row * 32, f"Measurement {row+1}")
            canvas.save()
        figure_run = "--figures" in sys.argv[2:]
        if figure_run:
            from reportlab.lib.utils import ImageReader
            pdf = work / "Figure study.pdf"
            drawing = BytesIO()
            canvas = Canvas(drawing, pagesize=(300, 400), invariant=True)
            canvas.drawImage(ImageReader(Image.new("RGB", (20, 12), "blue")), 40, 260, 80, 70)
            canvas.drawString(40, 244, "Figure 1. Input")
            canvas.rect(120, 90, 130, 80)
            canvas.line(120, 90, 245, 160)
            canvas.drawString(120, 72, "Fig. 2. Output")
            canvas.save()
            writer = PdfWriter()
            writer.append_pages_from_reader(PdfReader(BytesIO(drawing.getvalue())))
            writer.add_attachment("metadata.txt", b"reference")
            writer.write(pdf)
        sign_run = "--signatures" in sys.argv[2:]
        verify_run = "--verify-signatures" in sys.argv[2:]
        if sign_run or verify_run:
            sys.path.insert(0, str(REPO / "tests"))
            from privacy_samples import privacy_sample
            from signature_samples import signature_material
            from azeo_document_studio.pdf_signatures import sign_copy, verify
            identity, root, good, _ = signature_material()
            (work / "identity.p12").write_bytes(identity)
            (work / "root.der").write_bytes(root)
            (work / "evidence.crl").write_bytes(good)
            pdf = work / ("Sign sample.pdf" if sign_run else "Verify sample.pdf")
            source = privacy_sample()
            pdf.write_bytes(source if sign_run else sign_copy(source, identity, "fixture-password"))
        privacy_run = "--privacy" in sys.argv[2:]
        if privacy_run:
            sys.path.insert(0,str(REPO/"tests"))
            from privacy_samples import privacy_sample
            pdf=work/"Privacy sample.pdf"
            pdf.write_bytes(privacy_sample())
        form_run = "--forms" in sys.argv[2:]
        if form_run:
            sys.path.insert(0,str(REPO/"tests"))
            from form_samples import form_pages
            pdf=work/"Form sample.pdf"
            pdf.write_bytes(form_pages())
        advanced = "--advanced" in sys.argv[2:]
        if advanced:
            sys.path.insert(0, str(REPO / "tests"))
            from advanced_pdf_samples import layered
            pdf = work / "Layered sample.pdf"
            pdf.write_bytes(layered())
        object_run = "--objects" in sys.argv[2:]
        if object_run:
            sys.path.insert(0, str(REPO/"tests"))
            from object_samples import object_pages
            pdf = work/"Object sample.pdf"
            pdf.write_bytes(object_pages())
        print_run = "--print" in sys.argv[2:]
        if print_run:
            sys.path.insert(0,str(REPO/"tests"))
            from print_samples import print_pages
            pdf = work/"Print sample.pdf"
            pdf.write_bytes(print_pages())
        slide_run = "--slides" in sys.argv[2:]
        if slide_run:
            sys.path.insert(0,str(REPO/"tests"))
            from slide_samples import slide_pages
            pdf = work/"PowerPoint study.pdf"
            pdf.write_bytes(slide_pages())
        excel_locale = next((p for p in ("us","de") if "--excel-"+p in sys.argv[2:]), None)
        if excel_locale:
            sys.path.insert(0,str(REPO/"tests"))
            from table_samples import measurement_tables
            pdf = work / f"Excel {excel_locale}.pdf"
            pdf.write_bytes(measurement_tables())
        word_profile = next((p for p in ("semantic","fixed") if "--word-"+p in sys.argv[2:]), None)
        if word_profile:
            sys.path.insert(0, str(REPO / "tests"))
            from word_samples import word_pages
            pdf = work / f"Word {word_profile}.pdf"
            pdf.write_bytes(word_pages())
        equation_run = "--equations" in sys.argv[2:]
        if equation_run:
            sys.path.insert(0, str(REPO / "tests"))
            from equation_samples import equation_pages
            pdf = work / "Equation study.pdf"
            pdf.write_bytes(equation_pages())
        table_run = "--tables" in sys.argv[2:]
        if table_run:
            sys.path.insert(0, str(REPO / "tests"))
            from table_samples import measurement_tables
            pdf = work / "Table study.pdf"
            pdf.write_bytes(measurement_tables())
        ocr_run = "--ocr" in sys.argv[2:]
        if ocr_run:
            from PIL import ImageDraw, ImageFont
            import reportlab
            from reportlab.lib.utils import ImageReader
            pdf = work / "French scan.pdf"
            canvas = Canvas(str(pdf), pagesize=(400, 180), invariant=True)
            with Image.new("L", (1400, 210), 255) as scan:
                font = ImageFont.truetype(str(Path(reportlab.__file__).parent / "fonts/Vera.ttf"), 66)
                ImageDraw.Draw(scan).text((40,50), "École française", font=font, fill=0)
                canvas.drawImage(ImageReader(scan), 20, 60, 365, 55)
            canvas.save()
        edit_run = "--pdf-edits" in sys.argv[2:]
        first = notes
        comparison = "--compare" in sys.argv[2:]
        if comparison:
            sys.path.insert(0, str(REPO / "tests"))
            from compare_samples import pages
            pdf = work / "Compare original.pdf"
            first = work / "Compare revision.pdf"
            pdf.write_bytes(pages(("First", False), ("Last", False)))
            first.write_bytes(pages(("Added", False), ("First", False), ("Last", True)))
            revised_bytes = first.read_bytes()
        office_run = "--office" in sys.argv[2:]
        if office_run:
            sys.path.insert(0, str(REPO/"tests"))
            from interchange_samples import office_fixture
            office_source = office_fixture("docx")
            first = work / "Source report.docx"
            first.write_bytes(office_source)
        if edit_run:
            first = work / "Appendix.pdf"
            appendix = Canvas(str(first), pagesize=(200,300), invariant=True)
            appendix.drawString(15,240,"Appendix")
            appendix.save()
        pdf_source = pdf.read_bytes()
        capture = Path(sys.argv[sys.argv.index("--capture") + 1]) if "--capture" in sys.argv else None
        if capture and sys.platform != "darwin":
            raise ValueError("The window capture uses the macOS test shell.")
        env = {**os.environ, "AZEO_SMOKE_FOLDER": folder}
        runtime = work / "runtime"
        runtime.mkdir(mode=0o700)
        env.update(TMPDIR=str(runtime), TEMP=str(runtime), TMP=str(runtime))
        if capture:
            env["AZEO_SMOKE_CAPTURE_EDITOR"] = "1"
        binary = Path(sys.argv[1]).resolve()
        paths = [str(first), str(pdf)]
        if large:
            oversized = work / "Above page limit.pdf"
            write_large_pdf(oversized, 5001)
            paths.append(str(oversized))
        if diagnostic:
            truncated = work / "Incomplete.pdf"
            truncated.write_bytes(b"%PDF-1.7\n")
            paths.append(str(truncated))
        result = subprocess.run([str(binary), *paths], cwd=work,
                                env=env,
                                capture_output=True, text=True, timeout=160)
        # GUI subsystem builds on Windows may have no attached stdout. This marker
        # is written only by the test build after the webview assertions resolve.
        report = work / "result.json"
        if not report.exists():
            raise RuntimeError(f"Native smoke did not finish ({result.returncode}). {result.stderr[-1500:]}")
        status = json.loads(report.read_text(encoding="utf-8"))
        print(status)
        if result.returncode or not status["passed"]:
            print(result.stderr[-800:], file=sys.stderr)
            raise SystemExit(1)
        leftovers = [p.name for p in runtime.iterdir() if p.name.startswith(("azeo-worker-", "azeo-tab-", "azeo-edit-"))]
        assert not leftovers, f"Native shutdown left {len(leftovers)} document or worker directories"
        if capture:
            shutil.copyfile(work / "editor.png", capture)
        if menus:
            from docx import Document
            assert len(Document(work / "Calibration.docx").paragraphs) > 0
            assert pdf.read_bytes() == pdf_source and notes.read_bytes() == original
            return
        if diagnostic or large or focus:
            assert pdf.read_bytes() == pdf_source
            return
        if advanced:
            from azeo_document_studio.pdf_layers import catalog_info
            saved = (work / "Calibration-edited.pdf").read_bytes()
            assert catalog_info(saved)["layers"][0].visible is False
            assert "Alpha Beta\nGamma" in PdfReader(BytesIO(saved)).pages[0].extract_text()
            assert pdf.read_bytes() == pdf_source
            return
        if comparison:
            assert pdf.read_bytes() == pdf_source and first.read_bytes() == revised_bytes
            return
        if sign_run or verify_run:
            assert pdf.read_bytes() == pdf_source
            if sign_run:
                copy = (work / "Signed-copy.pdf").read_bytes()
                assert copy.startswith(pdf_source)
                [report] = verify(copy, root, good)
                assert report.signature_valid and report.trust == "trusted"
            return
        if benchmark:
            return
        if privacy_run:
            clean=PdfReader(work/"Redacted-copy.pdf")
            assert not clean.attachments and not clean.pages[0].extract_text().strip()
            assert clean.pages[0].images[0].image.getpixel((200,385)) == (0,0,0)
            book=PdfReader(work/"Privacy-copy.pdf")
            assert book.is_encrypted and book.decrypt("open-sample")==1
            assert "PRIVATE FIXTURE" in book.pages[0].extract_text() and pdf.read_bytes()==pdf_source
            return
        if form_run:
            copy = PdfReader(work/"Calibration-edited.pdf")
            assert "/AcroForm" not in copy.root_object and "Pump 04" in copy.pages[0].extract_text()
            assert pdf.read_bytes()==pdf_source
            return
        if object_run:
            copy = PdfReader(work/"Calibration-edited.pdf")
            assert copy.pages[0].extract_text().splitlines()[:2] == ["INPUT 04", "CHANNEL 08"]
            assert copy.pages[1].extract_text().count("CHANNEL 08")==2
            assert pdf.read_bytes()==pdf_source
            return
        if print_run:
            copy = PdfReader(work/"Review-print.pdf")
            assert len(copy.pages)==4 and tuple(copy.pages[0].mediabox[2:]) == (792,612)
            assert pdf.read_bytes()==pdf_source
            return
        if office_run:
            assert first.read_bytes() == office_source
            assert "Added measurement" in (work/"Review-copy.md").read_text()
            assert "Added measurement" in (work/"Review.html").read_text()
            with ZipFile(work/"Review.epub") as book:
                assert b"Added measurement" in book.read("EPUB/document.xhtml")
            return
        if slide_run:
            from pptx import Presentation
            deck = Presentation(work/"Calibration.pptx")
            assert len(deck.slides[0].shapes)==5 and deck.slides[0].shapes[1].text=="Calibration report"
            assert pdf.read_bytes()==pdf_source
            return
        if excel_locale:
            from openpyxl import load_workbook
            book = load_workbook(work/"Calibration.xlsx")
            assert book["Table 1"]["B7"].value == (2.5 if excel_locale=="us" else 2500)
            assert book["Table 1"]["D4"].data_type=="s"
            assert book["Cell evidence"].max_row==25 and len(book["Table images"]._images)==2
            assert pdf.read_bytes()==pdf_source
            return
        if word_profile:
            from docx import Document
            with ZipFile(work / "Calibration.docx") as package:
                from hashlib import sha256
                assert sha256(pdf_source).hexdigest().encode() in package.read("customXml/azeo-source-map.xml")
            assert pdf.read_bytes() == pdf_source
            word = Document(work / "Calibration.docx")
            if word_profile == "fixed":
                assert [(s.page_width.pt,s.page_height.pt) for s in word.sections] == [(420,500),(420,400),(200,320)]
            else:
                assert word.tables[0].cell(2,1).text=="-1.20E-03"
            return
        if equation_run:
            with ZipFile(work / "Calibration.zip") as package:
                assert package.read("source.pdf") == pdf_source
                record = json.loads(package.read("equations.json"))
                equations = record["pages"][0]["regions"]
                assert equations[2]["latex"] == r"y=\frac{7}{9}"
                assert package.read(equations[2]["path"]).startswith(b"\x89PNG")
                assert record["pages"][1]["regions"][0]["latex"] is None
            return
        if table_run:
            with ZipFile(work / "Calibration.zip") as package:
                assert package.read("source.pdf") == pdf_source
                record = json.loads(package.read(json.loads(package.read("manifest.json"))["table_structure"]))
                assert len(record["tables"]) == 1
                first, second = record["tables"][0]["fragments"]
                assert first["cells"][0]["column_span"] == 4 and second["repeated_header_rows"] == 2
                assert any(c["text"] == "-1.20E-03" for c in first["cells"])
            return
        if ocr_run:
            from azeo_document_studio.pdf_renderer import render
            result = (work / "Calibration-edited.pdf").read_bytes()
            assert pdf.read_bytes() == pdf_source and render(result, 0) == render(pdf_source, 0)
            assert "française" in PdfReader(BytesIO(result)).pages[0].extract_text()
            return
        if figure_run:
            with ZipFile(work / "Calibration.zip") as package:
                assert package.read("source.pdf") == pdf_source
                catalog = json.loads(package.read("document-assets.json"))
                regions = catalog["pages"][0]["figures"]
                assert [r["kind"] for r in regions] == ["raster", "vector"]
                assert [a["name"] for a in catalog["attachments"]] == ["metadata.txt"]
                assert all(package.read(r["path"]).startswith(b"\x89PNG") for r in regions)
                assert b"figures.md" in package.read("document.md")
            return
        if layout_run:
            with ZipFile(work / "Calibration.zip") as package:
                assert package.read("source.pdf") == pdf_source
                model = json.loads(package.read("native-layout.json"))
                text = package.read(model["markdown_path"]).decode()
                page = model["pages"][0]
                assert page["method"] == "two_columns"
                lines = [text[slice(*b["markdown_range"])] for b in page["blocks"]]
                assert lines == ["Measurement 1", "Measurement 2", "Measurement 3",
                                 "Channel 1", "Channel 2", "Channel 3"]
            return
        if edit_run:
            import pypdfium2 as pdfium
            from contextlib import closing
            from azeo_document_studio.pdf_viewer import document_text, outline
            assert pdf.read_bytes() == pdf_source
            result = (work / "Calibration-edited.pdf").read_bytes()
            reader = PdfReader(BytesIO(result))
            assert len(reader.pages) == 3
            assert reader.pages[0]["/Annots"][0].get_object()["/Contents"] == "Check value"
            assert reader.pages[1]["/Annots"][0].get_object()["/Subtype"] == "/Highlight"
            with closing(pdfium.PdfDocument(result)) as doc:
                assert document_text(doc) == ["Café -0.82\nCafé -0.82","Q","Appendix"]
                assert outline(doc)[0]["page"] == 0
            return
        assert notes.read_bytes() == original
        saved = (work / "Review-copy.md").read_bytes()
        assert saved == (original.replace(b"# Review", b"# Reviewed", 1)
                         .replace(b"| Estimate | 2 |", b"| Estimate | 3 |")
                         .replace(b"$x^2$", b"$x^3$")
                         .replace(b"![Plot](plot.png)", b"![Figure](<plot.png>)"))
        with ZipFile(work / "Calibration.zip") as exported:
            assert exported.testzip() is None
            assert exported.read("source.pdf") == pdf.read_bytes()
            model = json.loads(exported.read("document-model.json"))
            assert len(model["pages"]) == 3 and model["schema_version"] == "1.0.0"


if __name__ == "__main__":
    main()
