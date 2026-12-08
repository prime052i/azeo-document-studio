"""Compare a reconstructed PDF table with its externally authored DOCX counterpart."""
from io import BytesIO
from pathlib import Path
import sys

from docx import Document
from openpyxl import load_workbook
from azeo_document_studio.core import convert


def compare(folder: Path) -> None:
    expected = [[cell.text.strip() for cell in row.cells] for row in Document(folder/"source.docx").tables[0].rows]
    pdf = (folder/"table.pdf").read_bytes()
    book = load_workbook(BytesIO(convert(pdf, "xlsx", "structured")[0]))
    assert book.sheetnames == ["Sources", "Table 1"]
    actual = [list(row) for row in book["Table 1"].values]
    assert actual == expected
    print(f"{sum(map(len,expected))} exact cells including {sum(v.isdecimal() for row in expected for v in row)} numeric strings")


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
