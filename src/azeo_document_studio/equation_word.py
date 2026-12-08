"""A formula-focused Word review with native Office Math and PDF evidence."""
from collections.abc import Callable
from io import BytesIO

from PIL import Image

from .document_model import NativeDocument
from .equation_export import MAX_CROP_PIXELS, MAX_EQUATIONS, crop_rect
from .equations import Equation, Fraction


def append_office_math(paragraph, equation: Equation) -> None:
    from docx.oxml import OxmlElement
    def element(name, parent):
        item = OxmlElement("m:"+name)
        parent.append(item)
        return item
    def text(parent, value):
        element("t",element("r",parent)).text = value
    math = element("oMath",paragraph._p)
    for term in equation.items:
        if isinstance(term,Fraction):
            node = element("f",math)
            text(element("num",node),term.numerator)
            text(element("den",node),term.denominator)
        elif term.sup or term.sub:
            kind = "sSubSup" if term.sub and term.sup else "sSub" if term.sub else "sSup"
            node = element(kind, math)
            text(element("e",node),term.text)
            if term.sub:
                text(element("sub",node),term.sub)
            if term.sup:
                text(element("sup",node),term.sup)
        else:
            text(math,term.text)


def formula_document(data: bytes, document: NativeDocument, render: Callable[[bytes,int],bytes]) -> bytes:
    """Create a formula review DOCX with editable candidates beside their source crops."""
    from docx import Document
    from docx.shared import Inches
    word = Document()
    word.add_heading("Formula review",0)
    word.core_properties.comments = "Source PDF SHA-256 "+document.source_sha256
    pixels = count = total_bytes = 0
    for page in document.pages:
        word.add_heading(f"Source page {page.number}",1)
        for warning in page.equation_warnings:
            word.add_paragraph(warning)
        if not page.equations:
            word.add_paragraph("No supported native formula region detected.")
            continue
        with Image.open(BytesIO(render(data,page.number-1))) as image:
            for index, equation in enumerate(page.equations,1):
                rect = crop_rect(page,equation,image)
                pixels += (rect[2]-rect[0])*(rect[3]-rect[1])
                count += 1
                if count>MAX_EQUATIONS or pixels>MAX_CROP_PIXELS:
                    raise ValueError("Formula review exceeds its crop or region budget")
                word.add_heading(f"Equation {index}",2)
                with image.crop(rect) as crop, BytesIO() as stream:
                    crop.save(stream,format="PNG")
                    total_bytes += stream.tell()
                    if total_bytes > 50*1024*1024:
                        raise ValueError("Formula evidence exceeds 50 MiB")
                    stream.seek(0)
                    width = min(6.0, (equation.bounds[2]-equation.bounds[0])/72, 4*crop.width/crop.height)
                    pic = word.add_picture(stream,width=Inches(width))
                    pic._inline.docPr.set("descr",f"Source equation {index} on PDF page {page.number}")
                if equation.items:
                    append_office_math(word.add_paragraph(),equation)
                word.add_paragraph(equation.review)
    out = BytesIO()
    word.save(out)
    return out.getvalue()
