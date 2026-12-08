from io import BytesIO
from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Inches


def office_fixture(ext: str) -> bytes:
    if ext == "docx":
        office = Document()
        office.add_heading("Calibration review", level=1)
        office.add_paragraph("[reference](file.txt) & gain -0.82")
        office.part.relate_to("https://example.invalid/report", RT.HYPERLINK, is_external=True)
        office.add_table(rows=1, cols=2).cell(0, 1).text = "12 kPa"
    elif ext == "xlsx":
        office = Workbook()
        office.active.title = "Last"
        sheet = office.create_sheet("First", 0)
        sheet["B4"] = -0.82
        sheet["D7"] = "=1+2"
        sheet["F2"] = "0014"
    else:
        office = Presentation()
        for title in ("A", "B"):
            slide = office.slides.add_slide(office.slide_layouts[6])
            slide.shapes.add_textbox(0, 0, Inches(3), Inches(1)).text = "Slide " + title
            slide.notes_slide.notes_text_frame.text = "Notes " + title
        slide_ids = office.slides._sldIdLst
        slide_ids.insert(0, slide_ids[-1])
    out = BytesIO()
    office.save(out)
    return out.getvalue()
