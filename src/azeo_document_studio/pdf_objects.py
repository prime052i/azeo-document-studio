"""Identify and edit narrowly qualified, individual PDF painting operations."""
from copy import copy
from dataclasses import dataclass
from hashlib import sha256
from math import isfinite

from pypdf import PageObject
from pypdf.generic import ByteStringObject, FloatObject, NameObject, TextStringObject
from reportlab.pdfbase import pdfmetrics

from .document_model import Box, PageGeometry

FONT_NAMES = frozenset(name for name in pdfmetrics.standardFonts if name not in {"Symbol","ZapfDingbats"})
PASSIVE = frozenset(b"BT ET Tf TL Tm Td TD T* Tj TJ ' \" m l c v y h re S s f F f* B B* b b* n w J j M d i g G rg RG k K CS cs SC SCN sc scn ri Do sh MP DP EMC BMC BDC".split())


class ObjectEditError(ValueError):
    """An object edit cannot preserve the supported appearance contract."""


@dataclass(frozen=True)
class ObjectEdit:
    kind: str
    page: int
    object_id: str
    text: str = ""
    rect: Box | None = None


@dataclass(frozen=True)
class ObjectInfo:
    id: str
    kind: str
    bounds: Box
    text: str
    font: str
    font_size: float = 0


@dataclass
class State:
    safe: bool = True
    font: str = ""
    size: float = 0


def _geometry(page: PageObject) -> PageGeometry:
    return PageGeometry.from_pdf(tuple(map(float,page.mediabox)),tuple(map(float,page.cropbox)),
                                 page.rotation,float(page.user_unit))


def _visible(geometry: PageGeometry, pdf_bounds: Box) -> Box | None:
    left, top, right, bottom = geometry.pdf_to_page.box(pdf_bounds)
    bounds = (left/geometry.width,top/geometry.height,right/geometry.width,bottom/geometry.height)
    return bounds if all(isfinite(v) and 0<=v<=1 for v in bounds) and left<right and top<bottom else None


def _font(page: PageObject, key: str) -> str:
    resources = page.get("/Resources")
    refs = resources.get_object().get("/Font") if resources else None
    if not refs or key not in refs.get_object():
        return ""
    font = refs.get_object()[key]
    name = str(font.get("/BaseFont","")).lstrip("/")
    if (name not in FONT_NAMES or font.get("/Subtype")!="/Type1" or font.get("/Encoding","/StandardEncoding")
            not in ("/WinAnsiEncoding","/MacRomanEncoding")
            or any(k in font for k in ("/ToUnicode","/Widths","/FontDescriptor"))):
        return ""
    return name


def inventory(page: PageObject, source_hash: str, page_index: int) -> dict[int, ObjectInfo]:
    geom = _geometry(page)
    content = page.get_contents()
    if content is None:
        return {}
    ops = content.operations
    if len(ops)>60_000:
        raise ObjectEditError("Page exceeds the object editing budget")
    objects = {}
    state = State()
    stack = []
    marked = 0
    text_start = -1
    for i,(args,op) in enumerate(ops):
        if op == b"q":
            stack.append(copy(state))
        elif op == b"Q":
            if not stack:
                raise ObjectEditError("Unbalanced PDF graphics state")
            state = stack.pop()
        elif op in {b"BMC",b"BDC"}:
            marked += 1
        elif op == b"EMC":
            marked -= 1
            if marked < 0:
                raise ObjectEditError("Unbalanced marked content")
        elif op == b"BT":
            text_start = i
        elif op == b"ET":
            text_start = -1
        elif op == b"Tf" and len(args)==2:
            state.font,state.size = _font(page,str(args[0])),float(args[1])
        elif op == b"cm":
            if len(args)!=6:
                raise ObjectEditError("Invalid object transformation")
            # A single q/cm/Do/Q group paints one image occurrence. Its matrix
            # can change without moving any other use of the same XObject.
            if state.safe and not marked and i>0 and ops[i-1][1]==b"q" and i+2<len(ops) and (
                    ops[i+1][1]==b"Do" and ops[i+2][1]==b"Q" and len(ops[i+1][0])==1):
                a,b,c,d,x,y=map(float,args)
                xo = page.get("/Resources")
                refs = xo.get_object().get("/XObject") if xo else None
                name = ops[i+1][0][0]
                if refs and name in refs.get_object() and refs.get_object()[name].get("/Subtype")=="/Image":
                    bounds = _visible(geom,(x,y,x+a,y+d))
                    if b==c==0 and a>0 and d>0 and bounds:
                        key = f"{source_hash}-{page_index}-{i}"
                        objects[i]=ObjectInfo(key,"image",bounds,"","")
            if tuple(args)!=(1,0,0,1,0,0):
                state.safe=False
        elif (op == b"re" and state.safe and not marked and text_start < 0 and len(args) == 4
              and i > 0 and ops[i-1][1] == b"n" and i+1 < len(ops)
              and ops[i+1][1] in {b"S", b"s", b"f", b"F", b"f*", b"B", b"B*", b"b", b"b*"}):
            x, y, width, height = map(float, args)
            bounds = _visible(geom, (x, y, x+width, y+height))
            if bounds and width > 0 and height > 0:
                objects[i] = ObjectInfo(f"{source_hash}-{page_index}-{i}", "rectangle", bounds, "", "")
        elif op == b"Tj" and state.safe and not marked and state.font and 0<state.size<=500 and len(args)==1:
            ends = [token for _,token in ops[i+1:i+3]]
            isolated_end = ends[:1] == [b"ET"] or ends == [b"T*", b"ET"]
            if (text_start<0 or not 1<=i-text_start<=8 or ops[i-1][1]!=b"Tm"
                    or any(token not in {b"Tf",b"TL",b"Tm"} for _,token in ops[text_start+1:i])
                    or not isolated_end):
                continue
            matrix = ops[i-1][0]
            raw = args[0]
            if len(matrix)!=6 or tuple(matrix[:4])!=(1,0,0,1) or not isinstance(raw,(TextStringObject,ByteStringObject)):
                continue
            original = raw.original_bytes if isinstance(raw,TextStringObject) else bytes(raw)
            if not original or len(original)>512 or any(c<32 or c>126 for c in original):
                continue
            text=original.decode("ascii")
            width=pdfmetrics.stringWidth(text,state.font,state.size)
            ascent,descent=pdfmetrics.getAscentDescent(state.font,state.size)
            x,y=map(float,matrix[4:])
            bounds=_visible(geom,(x,y+descent,x+width,y+ascent))
            if bounds:
                key=f"{source_hash}-{page_index}-{i}"
                objects[i]=ObjectInfo(key,"text",bounds,text,state.font,state.size)
        elif op in {b"Tr",b"Ts",b"Tc",b"Tw",b"Tz"}:
            if len(args)!=1 or args[0]!=(100 if op==b"Tz" else 0):
                state.safe=False
        elif op not in PASSIVE:
            state.safe=False
        if len(objects)>256 or len(stack)>128:
            raise ObjectEditError("Page exceeds the object editing budget")
    if stack or marked:
        raise ObjectEditError("Unbalanced page content")
    return objects


def page_objects(data: bytes, index: int) -> list[ObjectInfo]:
    from .pdf_edit import _editable
    reader = _editable(data)
    if not 0<=index<len(reader.pages):
        raise ObjectEditError("Page is outside the document")
    if "/StructTreeRoot" in reader.root_object:
        raise ObjectEditError("Tagged documents require a structure-aware object editor")
    return list(inventory(reader.pages[index],sha256(data).hexdigest(),index).values())


def _reflow(page: PageObject, item: ObjectInfo, edit: ObjectEdit) -> list:
    from .pdf_edit import _original_rect
    if edit.rect is None or not 1 <= len(edit.text) <= 2048 or any(
        ch != "\n" and not 32 <= ord(ch) <= 126 for ch in edit.text
    ):
        raise ObjectEditError("Reflow accepts up to 2048 printable ASCII characters and line breaks")
    x0, y0, x1, y1 = map(float, _original_rect(page, edit.rect))
    measure = lambda value: pdfmetrics.stringWidth(value, item.font, item.font_size)
    lines = []
    for paragraph in edit.text.split("\n"):
        if paragraph and (paragraph.strip() != paragraph or "  " in paragraph):
            raise ObjectEditError("Use single spaces between words or explicit line breaks")
        line = ""
        for word in paragraph.split(" "):
            if measure(word) > x1 - x0:
                raise ObjectEditError("A word is wider than the reflow box")
            candidate = line + " " + word if line else word
            if line and measure(candidate) > x1 - x0:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    ascent, descent = pdfmetrics.getAscentDescent(item.font, item.font_size)
    baseline = y1 - ascent
    leading = 1.2 * item.font_size
    if baseline - (len(lines)-1)*leading + descent < y0 - 1e-7:
        raise ObjectEditError("Reflow text does not fit the selected box height")
    result = []
    for number, line in enumerate(lines):
        result.append(([FloatObject(v) for v in (1, 0, 0, 1, x0, baseline-number*leading)], b"Tm"))
        result.append(([ByteStringObject(line.encode("ascii"))], b"Tj"))
    return result


def replace_object(page: PageObject, source_hash: str, edit: ObjectEdit) -> None:
    candidates=inventory(page,source_hash,edit.page)
    selected=next(((i,item) for i,item in candidates.items() if item.id==edit.object_id),None)
    if selected is None:
        raise ObjectEditError("This object changed or is outside the editable subset")
    index,item=selected
    stream=page.get_contents()
    operations = list(stream.operations)
    if item.kind=="text" and edit.kind=="text-object":
        if not 1<=len(edit.text)<=512 or not all(32<=ord(ch)<=126 for ch in edit.text):
            raise ObjectEditError("Replacement needs 1–512 printable ASCII characters in the original font")
        if pdfmetrics.stringWidth(edit.text,item.font,1)>pdfmetrics.stringWidth(item.text,item.font,1)+1e-8:
            raise ObjectEditError("Replacement text exceeds the original advance width")
        operations[index]=([ByteStringObject(edit.text.encode("ascii"))],b"Tj")
    elif item.kind == "text" and edit.kind == "reflow-object":
        operations[index-1:index+1] = _reflow(page, item, edit)
    elif item.kind == "rectangle" and edit.kind == "rectangle-object" and edit.rect is not None:
        from .pdf_edit import _original_rect
        x0, y0, x1, y1 = map(float, _original_rect(page, edit.rect))
        operations[index] = ([FloatObject(v) for v in (x0, y0, x1-x0, y1-y0)], b"re")
    elif item.kind=="image" and edit.kind=="image-object" and edit.rect is not None:
        from .pdf_edit import _original_rect
        x0,y0,x1,y1=map(float,_original_rect(page,edit.rect))
        operations[index]=([FloatObject(v) for v in (x1-x0,0,0,y1-y0,x0,y0)],b"cm")
    else:
        raise ObjectEditError("Selected object does not match the edit")
    # Rebind just this page. A cloned PDF may share its old content stream or
    # XObject resources with other pages.
    stream.operations = operations
    page[NameObject("/Contents")] = page.indirect_reference.pdf._add_object(stream)
