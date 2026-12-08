"""Roundtrip the typed workbook through an independent, headless Calc process."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile

from openpyxl import load_workbook
from azeo_document_studio.core import convert
from table_samples import measurement_tables


def check(renderer: Path, source_folder: Path) -> None:
    from docx import Document
    word = Document(source_folder/"source.docx")
    rows = [[c.text.strip() for c in r.cells] for r in word.tables[0].rows]
    pdf = (source_folder/"table.pdf").read_bytes()
    workbook = load_workbook(BytesIO(convert(pdf,"xlsx","typed-en-US")[0]))
    data = list(workbook["Table 1"].values)
    numbers = 0
    for expected, actual in zip(rows,data,strict=True):
        for label, value in zip(expected,actual,strict=True):
            if label.isdecimal():
                assert type(value) is int and value==int(label)
                numbers += 1
            else:
                assert label==value
    assert numbers==16
    print("All 16 W3C numeric values were numeric Excel cells. The other nine strings matched.")
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        out=root/"out"
        out.mkdir()
        for profile in ("en-US","de-DE"):
            (root/(profile+".xlsx")).write_bytes(convert(measurement_tables(),"xlsx","typed-"+profile)[0])
        subprocess.run([str(renderer),"--headless","-env:UserInstallation="+(root/"user").as_uri(),
                        "--convert-to","xlsx:Calc MS Excel 2007 XML","--outdir",str(out),
                        str(root/"en-US.xlsx"),str(root/"de-DE.xlsx")],check=True,timeout=120,stdout=subprocess.PIPE)
        for profile, expected in (("en-US",2.5),("de-DE",2500)):
            book=load_workbook(out/(profile+".xlsx"))
            table=book["Table 1"]
            assert table["B7"].data_type=="n" and table["B7"].value==expected
            assert table["D4"].value=="=2+2" and table["D4"].data_type=="s"
            assert book["Cell evidence"].max_row==25
            assert len(book["Table images"]._images)==2
        print("Calc preserved both locale interpretations, literal formula-like content, 24 cell records and two images.")


if __name__=="__main__":
    check(Path(sys.argv[1]),Path(sys.argv[2]))
