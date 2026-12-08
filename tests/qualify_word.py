"""Render generated DOCX files independently, then compare reopened page pixels and editable objects."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tempfile

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.shared import Pt
from PIL import Image, ImageChops, ImageStat
from pypdf import PdfReader

from azeo_document_studio.core import convert, render
from word_samples import word_pages


def check(executable: Path, letter: bool = False) -> None:
    source = word_pages()
    if letter:
        from pypdf import PdfWriter
        from pypdf.generic import RectangleObject
        writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
        for page in writer.pages:
            bounds = (0,0,792,612) if page.rotation in (90,270) else (0,0,612,792)
            page.mediabox = RectangleObject(bounds)
            page.cropbox = RectangleObject(bounds)
        stream=BytesIO()
        writer.write(stream)
        source=stream.getvalue()
    with tempfile.TemporaryDirectory(prefix="azeo-word-check-") as folder:
        work = Path(folder)
        for profile in ("semantic","fixed"):
            (work/f"{profile}.docx").write_bytes(convert(source,"docx",profile)[0])
        reference = Document()
        sizes = [(612,792)]*3 if letter else [(420,500),(420,400),(200,320)]
        for i,(width,height) in enumerate(sizes):
            section = reference.sections[0] if i==0 else reference.add_section(WD_SECTION_START.NEW_PAGE)
            section.page_width,section.page_height = Pt(width),Pt(height)
            section.left_margin=section.right_margin=section.top_margin=section.bottom_margin=Pt(0)
            reference.add_paragraph(f"Reference {i+1}")
        reference.save(work/"control.docx")
        subprocess.run([str(executable),"--headless","-env:UserInstallation="+(work/"user").as_uri(),
                        "--convert-to","pdf:writer_pdf_Export","--outdir",str(work),
                        str(work/"fixed.docx"),str(work/"semantic.docx"),str(work/"control.docx")],check=True,timeout=120,stdout=subprocess.PIPE)
        fixed = (work/"fixed.pdf").read_bytes()
        actual = PdfReader(BytesIO(fixed))
        control = PdfReader(work/"control.pdf")
        assert len(actual.pages)==len(control.pages)==3
        disagreements = []
        stored = Document(work/"fixed.docx")
        assert [(section.page_width.pt,section.page_height.pt) for section in stored.sections]==sizes
        for i, page in enumerate(actual.pages):
            with Image.open(BytesIO(render(source,i))) as expected, Image.open(BytesIO(render(fixed,i))) as result:
                assert page.mediabox==control.pages[i].mediabox
                if result.size!=expected.size:
                    disagreements.append((i+1,result.size,expected.size))
                # Preserve physical pixel spacing. Pad only the outer edges for
                # the appearance metric when this renderer rounds paper sizes.
                size=(max(expected.width,result.width),max(expected.height,result.height))
                a,b=Image.new("RGB",size,"white"),Image.new("RGB",size,"white")
                a.paste(expected); b.paste(result)
                delta=ImageChops.difference(a,b)
                mean=sum(ImageStat.Stat(delta).mean)/3
                assert mean<3.0,(i,mean)
                print(f"Fixed page {i+1}: {page.mediabox.width} x {page.mediabox.height} pt, mean absolute channel error {mean:.4f}/255")
        doc=Document(work/"semantic.docx")
        semantic=PdfReader(work/"semantic.pdf")
        printed=" ".join(p.extract_text() for p in semantic.pages)
        assert "Pressure report" in printed and "-1.20E-03" in printed
        print(f"Semantic: {sum(bool(p.text.strip()) for p in doc.paragraphs)} nonempty body paragraphs, "
              f"{len(doc.tables)} editable table, {len(doc.inline_shapes)} source images, {len(semantic.pages)} rendered pages")
        assert not disagreements, f"External render differs from source raster dimensions (page, output, source): {disagreements}"


if __name__=="__main__":
    check(Path(sys.argv[1]), "--letter" in sys.argv[2:])
