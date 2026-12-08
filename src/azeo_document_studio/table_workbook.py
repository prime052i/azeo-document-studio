"""Write reconstructed native table fragments and their source-page map."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.worksheet.worksheet import Worksheet

from .document_model import NativeDocument
from .excel_evidence import CellEvidence
from .excel_values import Locale
from .table_grid import groups


def literal(sheet: Worksheet, row: int, column: int, value: str) -> None:
    # openpyxl truncates long strings and interprets a leading "=" as a formula.
    if len(value) > 32767 or ILLEGAL_CHARACTERS_RE.search(value):
        raise ValueError("A table cell cannot be represented losslessly in Excel")
    cell = sheet.cell(row, column, value)
    cell.data_type = "s"


def structured_workbook(document: NativeDocument, *, pdf: bytes | None = None, locale: Locale | None = None) -> bytes:
    book = Workbook()
    sources = book.active
    sources.title = "Sources"
    sources.append(["Sheet", "Source page", "Table ID", "First Excel row", "Last Excel row",
                    "Repeated header rows", "Left (pt)", "Top (pt)", "Right (pt)", "Bottom (pt)", "Review"])
    sources.freeze_panes = "A2"
    if (pdf is None) != (locale is None):
        raise ValueError("Typed Excel export requires source bytes and an explicit locale")
    evidence = CellEvidence(book, pdf, locale) if pdf is not None and locale is not None else None
    for index, fragments in enumerate(groups(document), 1):
        if index > 512:
            raise ValueError("The structured workbook exceeds 512 table sheets")
        sheet = book.create_sheet(f"Table {index}")
        offset = merge_count = 0
        for fragment in fragments:
            table = fragment.table
            for r, row in enumerate(table.rows, offset+1):
                if len(row) > 16384:
                    raise ValueError("The table exceeds the Excel column limit")
                for c, value in enumerate(row, 1):
                    literal(sheet, r, c, value)
            if table.grid:
                for cell in table.grid.cells:
                    if cell.row_span == 1 and cell.column_span == 1:
                        continue
                    merge_count += 1
                    if merge_count > 1024:
                        raise ValueError("The table sheet exceeds 1024 merged ranges")
                    row, col = offset+cell.row+1, cell.column+1
                    sheet.merge_cells(start_row=row, start_column=col, end_row=row+cell.row_span-1,
                                      end_column=col+cell.column_span-1)
            if evidence is not None:
                evidence.add(sheet,fragment,offset)
            first = offset+1
            offset += len(table.rows)
            sources.append([sheet.title, fragment.page.number, table.id, first, offset,
                            fragment.repeated_header_rows, *table.bbox, fragment.review if table.grid else
                            "Irregular grid. Review source rows and page."])
    for page in document.pages:
        if not page.tables:
            sources.append([None, page.number, None, None, None, None, None, None, None, None,
                            "No ruled native table detected."])
    book.properties.description = f"Source PDF SHA-256 {document.source_sha256}. Coordinates use the rotated visible page in points."
    if locale:
        book.properties.description += f" Source locale {locale}."
    output = BytesIO()
    book.save(output)
    return output.getvalue()
