"""Compare macOS PDFKit's file-only print output with the application's print sheets."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageStat
from pypdf import PdfReader
from azeo_document_studio.print_layout import PrintSettings, print_sheets
from azeo_document_studio.pdf_renderer import render
from print_samples import print_pages


def check(bridge: Path) -> None:
    with tempfile.TemporaryDirectory() as folder:
        for layout, paper in (("single","a4"),("booklet","letter")):
            reference = print_sheets(print_pages(), PrintSettings(paper,layout,"1-4"))
            prepared = Path(folder)/(layout+".pdf")
            prepared.write_bytes(reference)
            target = Path(folder)/(layout+"-system.pdf")
            subprocess.run([str(bridge), str(prepared), str(target)], check=True, timeout=60)
            if layout == "single":
                cancelled = Path(folder)/"cancelled.pdf"
                subprocess.run([str(bridge),str(prepared),str(cancelled),"--cancel-panel"],check=True,timeout=30)
                assert not cancelled.exists()
                print("macOS system print panel opened and cancelled")
            printed = target.read_bytes()
            pages = PdfReader(BytesIO(reference)).pages
            output = PdfReader(BytesIO(printed)).pages
            assert len(output) == len(pages)
            worst = 0.
            for index, page in enumerate(pages):
                for a,b in zip(page.mediabox,output[index].mediabox):
                    assert abs(float(a)-float(b)) < 1
                with Image.open(BytesIO(render(reference,index,1))) as expected, Image.open(BytesIO(render(printed,index,1))) as actual:
                    assert abs(expected.width-actual.width) <= 1 and abs(expected.height-actual.height) <= 1
                    size = (0,0,min(expected.width,actual.width),min(expected.height,actual.height))
                    diff = ImageChops.difference(expected.convert("RGB").crop(size),actual.convert("RGB").crop(size))
                    worst = max(worst,sum(ImageStat.Stat(diff).mean)/3)
            print(f"{paper} {layout}: {len(output)} system-printed pages, maximum mean RGB error {worst:.4f}/255")
            assert worst < 3


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
