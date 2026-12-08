"""Workbook source-cell records and visible PDF table crops for typed export."""
from io import BytesIO
from math import ceil, floor

from openpyxl import Workbook
from openpyxl.drawing.image import Image as DrawingImage
from openpyxl.worksheet.worksheet import Worksheet
from PIL import Image

from .excel_values import Locale, Value, parse
from .pdf_renderer import render
from .table_grid import Fragment


class CellEvidence:
    def __init__(self, book: Workbook, pdf: bytes, locale: Locale):
        self.pdf = pdf
        self.locale = locale
        self.sheet = book.create_sheet("Cell evidence")
        self.sheet.append(["Worksheet", "Address", "PDF page", "Table", "Row", "Column", "Row span", "Column span",
                           "Display text", "Cell type", "Unit", "Review", "Left (pt)", "Top (pt)", "Right (pt)", "Bottom (pt)"])
        self.sheet.freeze_panes = "C2"
        self.images = book.create_sheet("Table images")
        self.images.column_dimensions["A"].width = 100
        self.page = 0
        self.png = b""
        self.records = 0
        self.image_row = 1
        self.pixels = self.encoded = self.page_pixels = 0

    def _image(self, fragment: Fragment) -> None:
        page, table = fragment.page, fragment.table
        if self.page != page.number:
            scale = 1.5/page.geometry.user_unit
            self.page_pixels += ceil(page.geometry.width*scale)*ceil(page.geometry.height*scale)
            if self.page_pixels>120_000_000:
                raise ValueError("Excel page renders exceed the pixel budget")
            self.png = render(self.pdf, page.number-1)
            self.page = page.number
        self.images.cell(self.image_row,1,f"PDF page {page.number} · {table.id}")
        with Image.open(BytesIO(self.png)) as raster:
            sx,sy = raster.width/page.geometry.width,raster.height/page.geometry.height
            x0,y0,x1,y1 = table.bbox
            rect = max(0,floor(x0*sx)),max(0,floor(y0*sy)),min(raster.width,ceil(x1*sx)),min(raster.height,ceil(y1*sy))
            w,h = rect[2]-rect[0],rect[3]-rect[1]
            if w<=0 or h<=0:
                self.images.cell(self.image_row+1,1,"Table is outside the visible PDF page.")
                self.image_row += 3
                return
            self.pixels += w*h
            if self.pixels>48_000_000:
                raise ValueError("Excel table crops exceed the pixel budget")
            with raster.crop(rect) as crop:
                stream = BytesIO()
                crop.save(stream,format="PNG")
                self.encoded += stream.tell()
                if self.encoded > 48*1024*1024:
                    raise ValueError("Excel table images exceed 48 MiB")
                stream.seek(0)
                drawing = DrawingImage(stream)
            ratio = min(1,720/w,420/h)
            drawing.width,drawing.height = w*ratio,h*ratio
            self.images.add_image(drawing, f"A{self.image_row+1}")
            self.image_row += 2+ceil(drawing.height/20)

    def add(self, sheet: Worksheet, fragment: Fragment, offset: int) -> None:
        table = fragment.table
        self._image(fragment)
        if table.grid:
            cells = ((c.row,c.column,c.row_span,c.column_span,c.bounds,True) for c in table.grid.cells)
        else:
            cells = ((r,c,1,1,table.bbox,False) for r,row in enumerate(table.rows) for c in range(len(row)))
        for row,col,height,width,box,resolved in cells:
            self.records += 1
            if self.records>20_000:
                raise ValueError("Typed Excel export exceeds 20,000 evidence cells")
            raw = table.rows[row][col]
            target = sheet.cell(offset+row+1,col+1)
            value = parse(raw,self.locale) if resolved else Value("text",raw,reason="Irregular grid. Bounds refer to the table.")
            if value.kind in ("number","date"):
                target.value = value.value
                target.number_format = value.number_format
            self.sheet.append([sheet.title,target.coordinate,fragment.page.number,table.id,row+1,col+1,height,width,
                               raw,value.kind,value.unit,value.reason,*box])
            # Raw text may be interpreted as a formula, boolean or error by openpyxl.
            self.sheet.cell(self.records+1,9).data_type = "s"
