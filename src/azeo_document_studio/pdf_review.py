"""Visible review marks and lossless PDF page-stream compression."""
from pypdf import PdfWriter
from pypdf.generic import (ArrayObject, DecodedStreamObject, DictionaryObject, FloatObject,
                           NameObject, NumberObject, TextStringObject)
from reportlab.pdfbase.pdfmetrics import stringWidth

from .pdf_edit import _editable, _original_rect, _written
from .print_layout import PrintSettings


def review_copy(data: bytes, operation: str, text: str="", pages: str="") -> bytes:
    reader = _editable(data)
    writer = PdfWriter(clone_from=reader)
    if operation == "compress":
        if text or pages:
            raise ValueError("Lossless compression applies to the whole document")
        for page in writer.pages:
            page.compress_content_streams(level=9)
        result = _written(writer)
        return result if len(result)<len(data) else data
    if operation not in {"stamp","watermark"}:
        raise ValueError("Unknown review operation")
    if not 1<=len(text)<=64 or not text.strip() or any(ord(c)<32 or ord(c)>126 for c in text):
        raise ValueError("Enter 1–64 printable ASCII characters for the mark")
    chosen = PrintSettings(pages=pages).sheets(len(reader.pages))
    font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),
                           NameObject("/BaseFont"):NameObject("/Helvetica-Bold"),NameObject("/Encoding"):NameObject("/WinAnsiEncoding")})
    resources=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F0"):writer._add_object(font)})})
    for (number,) in chosen:
        page=writer.pages[number-1]
        stamp=operation=="stamp"
        rect=_original_rect(page,(.56,.05,.95,.14) if stamp else (.12,.42,.88,.58))
        w,h=float(rect.width),float(rect.height)
        rotation=page.rotation%360
        width,height=(h,w) if rotation in (90,270) else (w,h)
        transform={0:"",90:f"0 1 -1 0 {w} 0 cm",180:f"-1 0 0 -1 {w} {h} cm",270:f"0 -1 1 0 0 {h} cm"}[rotation]
        size=min(.57*height, .9*width/stringWidth(text,"Helvetica-Bold",1))
        x=(width-stringWidth(text,"Helvetica-Bold",size))/2
        y=(height-.72*size)/2
        border=f".65 .13 .12 RG 1 w 1 1 {max(width-2,0):.4f} {max(height-2,0):.4f} re S" if stamp else ""
        ink=".65 .13 .12 rg" if stamp else ".65 g"
        stream=DecodedStreamObject()
        stream.update({NameObject("/Type"):NameObject("/XObject"),NameObject("/Subtype"):NameObject("/Form"),
                       NameObject("/BBox"):ArrayObject([FloatObject(v) for v in (0,0,w,h)]),NameObject("/Resources"):resources})
        stream.set_data(f"q {transform} {border} {ink} BT /F0 {size:.5f} Tf {x:.5f} {y:.5f} Td <{text.encode().hex()}> Tj ET Q".encode())
        annotation=DictionaryObject({NameObject("/Type"):NameObject("/Annot"),
            NameObject("/Subtype"):NameObject("/Stamp" if stamp else "/Watermark"), NameObject("/Rect"):rect,
            NameObject("/F"):NumberObject(4),NameObject("/Contents"):TextStringObject(text),
            NameObject("/AP"):DictionaryObject({NameObject("/N"):writer._add_object(stream)})})
        writer.add_annotation(number-1,annotation)
    return _written(writer)
