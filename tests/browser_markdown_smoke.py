"""Manual Chrome smoke test. Run against the local dev server with Playwright installed."""
from pathlib import Path
import json
import sys
import tempfile
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright


def check_export(port: int = 8765, layout: bool = False, ocr: bool = False, tables: bool = False, equations: bool = False, word: bool = False, excel: bool = False, slides: bool = False, office: bool = False, printing: bool = False, objects: bool = False, forms: bool = False, privacy: bool = False, signatures: bool = False, comparison: bool = False, advanced: bool = False) -> None:
    url = f"http://127.0.0.1:{port}"
    with ZipFile(Path(__file__).parent / "fixtures" / "native-map-0.1.zip") as old:
        pdf = old.read("source.pdf")
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(accept_downloads=True)
        page.goto(url)
        page.locator("#file").set_input_files({"name":"landmarks.pdf","mimeType":"application/pdf","buffer":pdf})
        expect(page.locator("#status")).to_have_text("PDF opened")
        expect(page.locator("#image")).to_be_visible()
        assert page.locator("#image").evaluate("(img) => img.decode().then(() => img.naturalWidth)") > 0
        page.get_by_role("button", name="Extract Markdown").click()
        expect(page.locator("#status")).to_contain_text("Extraction complete")
        page.get_by_role("button", name="Preview").click()
        page.locator("article td").filter(has_text="-0.82").wait_for()
        if layout:
            page.locator("#fmt").select_option("layout-md")
        with page.expect_download() as event:
            page.get_by_role("button", name="Export", exact=True).click()
        exported = Path(tmp) / event.value.suggested_filename
        event.value.save_as(exported)
        with ZipFile(exported) as archive:
            assert archive.testzip() is None and archive.read("source.pdf") == pdf
            model = json.loads(archive.read(json.loads(archive.read("manifest.json"))["document_model"]))
            assert len(model["pages"]) == 3
            assert model["pages"][0]["geometry"]["rotation"] == 90
            assert archive.read("document.md").decode() == page.locator("#editor").input_value()
            if layout:
                record = json.loads(archive.read("native-layout.json"))
                text = archive.read(record["markdown_path"]).decode()
                page_two = record["pages"][1]
                assert [text[slice(*b["markdown_range"])] for b in page_two["blocks"]] == ["Café -0.82"] * 2
        page.get_by_role("button", name="Close PDF").click()
        expect(page.locator("#status")).to_have_text("PDF closed")
        print("Chrome", browser.version, "PASS open, render, extract, preview table, download ZIP, verify map and close")
        if advanced:
            from advanced_pdf_samples import drawn, layered, xfa_fixture
            from azeo_document_studio.pdf_layers import catalog_info
            from azeo_document_studio.pdf_renderer import render
            def open_pdf(data, name):
                page.locator("#file").set_input_files({"name":name,"mimeType":"application/pdf","buffer":data})
                expect(page.locator("#name")).to_have_text(name)
            open_pdf(drawn(), "Geometry.pdf")
            page.locator("#objectedit").click()
            expect(page.locator("#objectpanel")).to_be_visible()
            index = page.locator("#objectlist option").all_text_contents()
            page.locator("#objectlist").select_option(str(next(i for i,label in enumerate(index) if "Rectangle" in label)))
            for field, value in zip(page.locator("#objectbox input").all(),("20","60","50","80")):
                field.fill(value)
            with page.expect_download() as delivery:
                page.locator("#saveobject").click()
            assert render(delivery.value.path().read_bytes(),0) == render(drawn(rectangle=(60,80,90,80)),0)
            page.locator("#closeobject").click()
            open_pdf(layered(), "Layers.pdf")
            page.locator("#layers").click()
            with page.expect_download() as delivery:
                page.locator("#layersave").click()
            assert not catalog_info(delivery.value.path().read_bytes())["layers"][0].visible
            page.locator("#layerclose").click()
            open_pdf(xfa_fixture(), "Xfa.pdf")
            page.locator("#layers").click()
            expect(page.locator("#layerstatus")).to_contain_text("XFA form is read-only")
            page.locator("#layerclose").click()
            print("Chrome saved the edited rectangle and layer copies and reported read-only XFA")
        if comparison:
            from compare_samples import pages
            original = pages(("First", False), ("Last", False))
            revised = pages(("Added", False), ("First", False), ("Last", True))
            page.locator("#file").set_input_files({"name":"Original.pdf","mimeType":"application/pdf","buffer":original})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#compare").click()
            page.locator("#comparefile").set_input_files({"name":"Revision.pdf","mimeType":"application/pdf","buffer":revised})
            expect(page.locator("#comparediff")).to_contain_text("— → 1  added")
            expect(page.locator("#comparediff")).to_contain_text("2 → 3  changed (appearance)")
            page.locator("#comparedone").click()
            print("Chrome aligned the inserted page and identified the graphic change")
        if signatures:
            from privacy_samples import privacy_sample
            from signature_samples import signature_material
            identity,root,_,bad=signature_material()
            page.locator("#file").set_input_files({"name":"sample.pdf","mimeType":"application/pdf","buffer":privacy_sample()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#signatures").click();page.locator("#certop").select_option("sign")
            page.locator("#identityfile").set_input_files({"name":"fixture.p12","mimeType":"application/octet-stream","buffer":identity})
            page.locator("#identitypass").fill("fixture-password")
            with page.expect_download() as event:
                page.locator("#certapply").click()
            target=Path(tmp)/"signed.pdf";event.value.save_as(target)
            page.locator("#file").set_input_files(target)
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#signatures").click()
            page.locator("#certroot").set_input_files({"name":"root.der","mimeType":"application/octet-stream","buffer":root})
            page.locator("#certapply").click();expect(page.locator("#certstatus")).to_contain_text("Trust: trusted")
            page.locator("#certcrl").set_input_files({"name":"local.crl","mimeType":"application/octet-stream","buffer":bad})
            page.locator("#certapply").click();expect(page.locator("#certstatus")).to_contain_text("Revocation: revoked")
            page.locator("#certclose").click()
            print("Chrome signed a copy and verified trusted and revoked cases with local evidence")
        if privacy:
            from privacy_samples import privacy_sample
            from pypdf import PdfReader
            page.locator("#file").set_input_files({"name":"sample.pdf","mimeType":"application/pdf","buffer":privacy_sample()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            for action in ("redact","encrypt"):
                page.locator("#privacy").click()
                page.locator("#privacyop").select_option(action)
                if action=="redact":
                    for i,value in enumerate(("10","45","80","58")):
                        page.locator("#privbounds input").nth(i).fill(value)
                    page.locator("#addredact").click()
                else:
                    page.locator("#userpass").fill("open-sample")
                    page.locator("#ownerpass").fill("owner-sample")
                with page.expect_download() as event:
                    page.locator("#privsave").click()
                target=Path(tmp)/(action+".pdf");event.value.save_as(target)
                book=PdfReader(target)
                if action=="redact":
                    assert not book.attachments and not book.pages[0].extract_text().strip()
                    assert book.pages[0].images[0].image.getpixel((200,385))==(0,0,0)
                else:
                    assert book.is_encrypted and book.decrypt("open-sample")==1
            print("Chrome previewed a redaction region and downloaded redacted and protected copies")
        if forms:
            from form_samples import form_pages
            from pypdf import PdfReader
            page.locator("#file").set_input_files({"name":"fields.pdf","mimeType":"application/pdf","buffer":form_pages()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#reviewtools").click()
            page.locator("#reviewop").select_option("form")
            page.locator("input[data-field=Unit]").fill("Pump 04")
            page.locator("#flattenform").check()
            with page.expect_download() as event:
                page.locator("#reviewsave").click()
            result=Path(tmp)/"flat.pdf"
            event.value.save_as(result)
            flat=PdfReader(result)
            assert "/AcroForm" not in flat.root_object and "Pump 04" in flat.pages[0].extract_text()
            page.locator("#reviewclose").click()
            print("Chrome filled and flattened a two-page form")
        if objects:
            from object_samples import object_pages
            from pypdf import PdfReader
            page.locator("#file").set_input_files({"name":"objects.pdf","mimeType":"application/pdf","buffer":object_pages()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#objectedit").click()
            expect(page.locator("#objectlist option")).to_have_count(4)
            page.locator("#objectlist").select_option("1")
            page.locator("#objecttext").fill("INPUT 04")
            with page.expect_download() as event:
                page.locator("#saveobject").click()
            result=Path(tmp)/"edited.pdf"
            event.value.save_as(result)
            assert PdfReader(result).pages[0].extract_text().splitlines()[:2]==["CHANNEL 08","INPUT 04"]
            page.locator("#closeobject").click()
            print("Chrome edited only the selected repeated label and saved a separate PDF")
        if printing:
            from pypdf import PdfReader
            from print_samples import print_pages
            page.locator("#file").set_input_files({"name":"print.pdf","mimeType":"application/pdf","buffer":print_pages()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.get_by_role("button",name="Print setup…").click()
            page.locator("#imposition").select_option("booklet")
            page.locator("#printrange").fill("1-4")
            page.get_by_role("button",name="Prepare preview").click()
            expect(page.locator("#printstatus")).to_have_text("Print PDF ready")
            with page.expect_popup() as popup:
                page.locator("#openprint").click()
            popup.value.wait_for_load_state()
            assert popup.value.url.startswith("blob:")
            popup.value.close()
            with page.expect_download() as event:
                page.locator("#saveprint").click()
            target = Path(tmp)/"print-sheets.pdf"
            event.value.save_as(target)
            pages = PdfReader(target).pages
            assert len(pages)==2 and tuple(pages[0].mediabox[2:])==(792,612)
            page.locator("#printrange").fill("7")
            expect(page.locator("#printlinks")).to_be_hidden()
            page.get_by_role("button",name="Prepare preview").click()
            expect(page.locator("#printstatus")).to_contain_text("outside")
            page.locator("#doneprint").click()
            print("Chrome opened a booklet PDF preview, saved its sheets and rejected an invalid page range")
        if office:
            from interchange_samples import office_fixture
            page.on("dialog", lambda dialog: dialog.accept())
            for ext in ("docx", "xlsx", "pptx"):
                page.locator("#officefile").set_input_files({"name":"review."+ext, "mimeType":"application/octet-stream",
                                                            "buffer":office_fixture(ext)})
                expect(page.locator("#status")).to_have_text("Imported review."+ext+" as Markdown")
                assert "Text import." in page.locator("#editor").input_value()
                for fmt in ("html","epub"):
                    page.get_by_label("Publication format").select_option(fmt)
                    with page.expect_download() as event:
                        page.get_by_role("button",name="Export Markdown",exact=True).click()
                    file = Path(tmp)/(ext+"."+fmt)
                    event.value.save_as(file)
                    if fmt == "epub":
                        with ZipFile(file) as book:
                            assert b"Text import." in book.read("EPUB/document.xhtml")
                    else:
                        assert b"Text import." in file.read_bytes()
            print("Chrome imported DOCX, XLSX and PPTX and downloaded HTML and EPUB for each")
        if slides:
            from pptx import Presentation
            from slide_samples import slide_pages
            page.locator("#file").set_input_files({"name":"slides.pdf","mimeType":"application/pdf","buffer":slide_pages()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#fmt").select_option("editable-slides")
            with page.expect_download() as event:
                page.get_by_role("button", name="Export", exact=True).click()
            target=Path(tmp)/event.value.suggested_filename
            event.value.save_as(target)
            assert Presentation(target).slides[0].shapes[1].text=="Calibration report"
            print("Chrome editable PowerPoint download passed")
        if excel:
            from openpyxl import load_workbook
            from table_samples import measurement_tables
            page.locator("#file").set_input_files({"name":"excel.pdf","mimeType":"application/pdf","buffer":measurement_tables()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            for locale, expected in (("us",2.5),("de",2500)):
                page.locator("#fmt").select_option("excel-"+locale)
                with page.expect_download() as event:
                    page.get_by_role("button", name="Export", exact=True).click()
                downloaded = Path(tmp)/(locale+".xlsx")
                event.value.save_as(downloaded)
                assert load_workbook(downloaded)["Table 1"]["B7"].value==expected
            print("Chrome typed Excel locale downloads passed")
        if word:
            from docx import Document
            from word_samples import word_pages
            page.locator("#file").set_input_files({"name":"report.pdf","mimeType":"application/pdf","buffer":word_pages()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            for profile in ("semantic","fixed"):
                page.locator("#fmt").select_option(profile+"-docx")
                with page.expect_download() as event:
                    page.get_by_role("button", name="Export", exact=True).click()
                target=Path(tmp)/(profile+".docx")
                event.value.save_as(target)
                doc=Document(target)
                if profile=="fixed":
                    assert [(s.page_width.pt,s.page_height.pt) for s in doc.sections]==[(420,500),(420,400),(200,320)]
                else:
                    assert doc.tables[0].cell(2,1).text=="-1.20E-03"
            print("Chrome semantic and fixed-layout Word exports passed")
        if equations:
            from docx import Document
            from equation_samples import equation_pages
            page.locator("#file").set_input_files({"name":"math.pdf","mimeType":"application/pdf","buffer":equation_pages()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#fmt").select_option("equation-docx")
            with page.expect_download() as event:
                page.get_by_role("button", name="Export", exact=True).click()
            downloaded = Path(tmp) / event.value.suggested_filename
            event.value.save_as(downloaded)
            assert len(Document(downloaded).inline_shapes)==6
            print("Chrome formula review download and reopen passed")
        if tables:
            from openpyxl import load_workbook
            from table_samples import measurement_tables
            page.locator("#file").set_input_files({"name":"table.pdf","mimeType":"application/pdf","buffer":measurement_tables()})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#fmt").select_option("structured-xlsx")
            with page.expect_download() as event:
                page.get_by_role("button", name="Export", exact=True).click()
            downloaded = Path(tmp) / event.value.suggested_filename
            event.value.save_as(downloaded)
            sheet = load_workbook(downloaded)["Table 1"]
            assert sheet["B3"].value == "-1.20E-03" and "A5:D5" in sheet.merged_cells
            print("Chrome structured workbook download and reopen passed")
        if ocr:
            from pypdf import PdfReader
            from ocr_samples import LABELS, scan
            source = scan(LABELS["fra"])
            page.locator("#file").set_input_files({"name":"school.pdf","mimeType":"application/pdf","buffer":source})
            expect(page.locator("#status")).to_have_text("PDF opened")
            page.locator("#fmt").select_option("ocr-fra")
            expect(page.locator("#mode")).to_be_disabled()
            with page.expect_download() as event:
                page.get_by_role("button", name="Export", exact=True).click()
            assert event.value.suggested_filename == "school-searchable.pdf"
            downloaded = Path(tmp) / event.value.suggested_filename
            event.value.save_as(downloaded)
            assert "française" in PdfReader(downloaded).pages[0].extract_text()
            print("Chrome searchable PDF export passed")
        browser.close()


if __name__ == "__main__":
    check_export(int(sys.argv[1]) if len(sys.argv) > 1 else 8765, "--layout" in sys.argv[2:], "--ocr" in sys.argv[2:], "--tables" in sys.argv[2:], "--equations" in sys.argv[2:], "--word" in sys.argv[2:], "--excel" in sys.argv[2:], "--slides" in sys.argv[2:], "--office" in sys.argv[2:], "--print" in sys.argv[2:], "--objects" in sys.argv[2:], "--forms" in sys.argv[2:], "--privacy" in sys.argv[2:], "--signatures" in sys.argv[2:], "--compare" in sys.argv[2:], "--advanced" in sys.argv[2:])
