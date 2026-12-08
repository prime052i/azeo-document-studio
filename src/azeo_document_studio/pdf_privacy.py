"""Create separate AES-encrypted or image-only sanitized PDF copies."""
from dataclasses import dataclass
from io import BytesIO
from math import ceil, floor, isfinite

from PIL import Image, ImageDraw
from pypdf import PdfWriter
from pypdf.constants import UserAccessPermissions as Access
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from .document_model import Box, PageGeometry
from .native_pdf import inspect
from .pdf_edit import _editable, _written
from .pdf_renderer import render


@dataclass(frozen=True)
class Redaction:
    page: int
    rect: Box


def encrypt_copy(data: bytes, user_password: str, owner_password: str, allow_print: bool, allow_copy: bool) -> bytes:
    for password in (user_password,owner_password):
        if not isinstance(password,str) or not 1<=len(password)<=127 or not all(32<=ord(c)<=126 for c in password):
            raise ValueError("Use distinct open and owner passwords of 1–127 printable ASCII characters")
    if user_password == owner_password:
        raise ValueError("Choose different open and owner passwords")
    reader=_editable(data)
    permissions=Access(0xfffff0c0) | Access.EXTRACT_TEXT_AND_GRAPHICS
    if allow_print:
        permissions |= Access.PRINT | Access.PRINT_TO_REPRESENTATION
    if allow_copy:
        permissions |= Access.EXTRACT
    writer=PdfWriter(clone_from=reader)
    writer.encrypt(user_password,owner_password,permissions_flag=permissions,algorithm="AES-256")
    return _written(writer)


def redacted_copy(data: bytes, regions: list[Redaction]) -> bytes:
    reader=inspect(data)
    if not 1<=len(regions)<=256:
        raise ValueError("Choose 1–256 redaction regions")
    by_page: dict[int,list[Box]]={}
    for item in regions:
        if (type(item.page) is not int or not 0<=item.page<len(reader.pages) or len(item.rect)!=4
                or not all(type(v) in (int,float) and isfinite(v) for v in item.rect)
                or not (0<=item.rect[0]<item.rect[2]<=1 and 0<=item.rect[1]<item.rect[3]<=1)):
            raise ValueError("Each redaction must be inside its displayed page")
        by_page.setdefault(item.page,[]).append(item.rect)
    out=BytesIO()
    canvas=Canvas(out,invariant=True,pageCompression=1)
    canvas.setTitle("Redacted copy")
    pixels=0
    for index,page in enumerate(reader.pages):
        geometry=PageGeometry.from_pdf(tuple(map(float,page.mediabox)),tuple(map(float,page.cropbox)),page.rotation,float(page.user_unit))
        pixels+=ceil(2*geometry.width/geometry.user_unit)*ceil(2*geometry.height/geometry.user_unit)
        if pixels>100_000_000:
            raise ValueError("Redacted copy exceeds the pixel budget")
        with Image.open(BytesIO(render(data,index,2))) as source, source.convert("RGB") as clean:
            pen=ImageDraw.Draw(clean)
            for x0,y0,x1,y1 in by_page.get(index,[]):
                pen.rectangle((floor(clean.width*x0),floor(clean.height*y0),ceil(clean.width*x1)-1,ceil(clean.height*y1)-1),fill=(0,0,0))
            canvas.setPageSize((geometry.width,geometry.height))
            canvas.drawImage(ImageReader(clean),0,0,width=geometry.width,height=geometry.height)
            canvas.showPage()
    canvas.save()
    if out.tell()>96*1024*1024:
        raise ValueError("Redacted copy exceeds the output budget")
    return out.getvalue()
