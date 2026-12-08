"""Independent Impress rendering and a two-object edit/remove regression."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageStat
from pptx import Presentation
from pptx.util import Pt
from pypdf import PdfReader

from azeo_document_studio.core import convert, render
from slide_samples import slide_pages


def appearance(source: Image.Image, actual: Image.Image) -> float:
    difference=ImageChops.difference(source.convert("RGB"),actual.convert("RGB"))
    return sum(ImageStat.Stat(difference).mean)/3


def check(renderer: Path) -> None:
    source=slide_pages()
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        pptx=work/"converted.pptx"
        pptx.write_bytes(convert(source,"pptx","reconstruct")[0])
        deck=Presentation(pptx)
        title=deck.slides[0].shapes[1]
        # Remove all title glyphs to establish that the original label is not
        # duplicated in a visible background image.
        title.text_frame.clear()
        deck.slides[0].shapes[2].left=Pt(105)
        changed=work/"edited.pptx"
        deck.save(changed)
        subprocess.run([str(renderer),"--headless","-env:UserInstallation="+(work/"user").as_uri(),"--convert-to",
                        "pdf:impress_pdf_Export","--outdir",str(work),str(pptx),str(changed)],check=True,timeout=120,
                       stdout=subprocess.PIPE)
        actual=(work/"converted.pdf").read_bytes()
        edited=(work/"edited.pdf").read_bytes()
        assert len(PdfReader(BytesIO(actual)).pages)==2
        with Image.open(BytesIO(render(source,0))) as expected, Image.open(BytesIO(render(actual,0))) as page:
            assert abs(page.width-expected.width)<=1 and abs(page.height-expected.height)<=1
            crop=(0,0,min(page.width,expected.width),min(page.height,expected.height))
            error=appearance(expected.crop(crop),page.crop(crop))
            print(f"Editable slide mean RGB channel error {error:.4f}/255")
            assert error<4
        with Image.open(BytesIO(render(edited,0))) as page:
            assert max(ImageStat.Stat(page.crop((55,44,375,71))).stddev)<2
            old=page.convert("RGB").getpixel((65,310))
            moved=page.convert("RGB").getpixel((330,310))
            assert min(old)>250 and abs(moved[0]-217)<3 and abs(moved[1]-140)<3
        with Image.open(BytesIO(render(source,1))) as square, Image.open(BytesIO(render(actual,1))) as page:
            canvas=Image.new("RGB",page.size,"white")
            image=square.resize((round(page.height),page.height),Image.Resampling.LANCZOS)
            canvas.paste(image,((canvas.width-image.width)//2,0))
            error=appearance(canvas,page)
            print(f"Letterboxed page-image slide mean RGB channel error {error:.4f}/255")
            assert error<3


if __name__=="__main__":
    check(Path(sys.argv[1]))
