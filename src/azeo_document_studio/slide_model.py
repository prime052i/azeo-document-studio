"""Display-order primitives supported by the editable PowerPoint profile."""
from dataclasses import dataclass
from math import isfinite
from typing import Callable

from pdfplumber.page import Page
from pypdf import PageObject

from .document_model import Box, PageGeometry
from .native_pdf import page_box_mapper


class VisualFallback(ValueError):
    """The slide must retain its original appearance as an image."""


Color = tuple[int, int, int]


@dataclass(frozen=True)
class Label:
    bounds: Box
    text: str
    font: str
    size: float
    bold: bool
    italic: bool
    color: Color


@dataclass(frozen=True)
class Drawing:
    bounds: Box
    kind: str
    fill: Color | None
    stroke: Color | None
    width: float
    endpoints: tuple[float, float, float, float] | None


SHAPES = frozenset(b"q Q cm BT ET Tf TL Tj TJ T* Td TD Tm Tw Tc Ts Tr Tz ' \" rg RG g G w J j M n m l h re S f f* B B* b b* s".split())


def _preflight(raw: PageObject) -> None:
    if raw.rotation or raw.get("/Annots") or raw.get("/Group"):
        raise VisualFallback("Rotation, annotations or transparency require a page image")
    stream = raw.get_contents()
    if stream is None:
        return
    ops = stream.operations
    if len(ops)>50_000:
        raise VisualFallback("Page commands exceed the editable profile budget")
    for values, operator in ops:
        if operator not in SHAPES:
            raise VisualFallback("Page uses images, clipping or unsupported painting commands")
        if operator==b"cm" and tuple(values[:4])!=(1,0,0,1):
            raise VisualFallback("Transformed artwork requires a page image")
        if operator in (b"Tr",b"Tc",b"Tw",b"Ts",b"J",b"j") and values[0]!=0:
            raise VisualFallback("Text or stroke styling requires a page image")
        if operator==b"Tz" and values[0]!=100 or operator==b"w" and values[0]<=0:
            raise VisualFallback("Nonstandard scaling or hairline stroke requires a page image")


def _color(value) -> Color:
    numbers = (value,) if isinstance(value,(float,int)) else value
    if not isinstance(numbers,(list,tuple)) or len(numbers) not in (1,3):
        raise VisualFallback("Unsupported color space")
    if not all(isinstance(v,(float,int)) and 0<=v<=1 for v in numbers):
        raise VisualFallback("Unsupported color values")
    channels = tuple(round(v*255) for v in numbers)
    return channels*3 if len(channels)==1 else channels


def _label(obj: dict, box: Box, unit: float) -> Label:
    name = obj["fontname"].split("+")[-1]
    a,b,c,d = obj["matrix"][:4]
    if (abs(b)+abs(c)>1e-5 or a<=0 or abs(a-d)>1e-5 or box[2]<=box[0] or len(obj["text"])!=1
            or not obj["text"].isprintable()):
        raise VisualFallback("Complex glyph geometry or encoding requires a page image")
    families = {"Helvetica":"Arial", "Arial":"Arial", "ArialMT":"Arial", "Times":"Times New Roman",
                "TimesNewRomanPSMT":"Times New Roman", "TimesNewRomanPS":"Times New Roman",
                "Courier":"Courier New", "CourierNewPSMT":"Courier New", "CourierNewPS":"Courier New"}
    base, _, style = name.partition("-")
    family = families.get(base)
    if style not in ("","Roman","Bold","Italic","Oblique","BoldOblique","BoldItalic","BoldMT","ItalicMT","BoldItalicMT"):
        family = None
    if family is None:
        raise VisualFallback("Unqualified font mapping requires a page image")
    return Label(box,obj["text"],family,obj["size"]*unit,"Bold" in name,
                 "Italic" in name or "Oblique" in name,_color(obj["non_stroking_color"]))


def _same_line(left: Label, right: Label) -> bool:
    return (left.font==right.font and left.size==right.size and left.bold==right.bold and left.italic==right.italic
            and left.color==right.color and abs(left.bounds[1]-right.bounds[1])<0.1 and
            abs(left.bounds[2]-right.bounds[0])<=max(.06*left.size,.15))


def _drawing(obj: dict, bounds: Box, mapper: Callable[[Box],Box], unit: float) -> Drawing:
    kind = obj["object_type"]
    if kind not in ("line","rect") or obj.get("dash"):
        raise VisualFallback("Complex vector path requires a page image")
    fill = _color(obj["non_stroking_color"]) if obj["fill"] else None
    stroke = _color(obj["stroking_color"]) if obj["stroke"] else None
    if stroke is None and fill is None or kind=="line" and (fill or not stroke):
        raise VisualFallback("Unsupported path painting")
    ends = None
    if kind=="line":
        p,q = obj["pts"]
        a,b,_,_ = mapper((*p,*p))
        c,d,_,_ = mapper((*q,*q))
        ends = (a,b,c,d)
    return Drawing(bounds,kind,fill,stroke,(obj["linewidth"] or 1)*unit,ends)


def primitives(raw: PageObject, page: Page, geometry: PageGeometry) -> list[Label | Drawing]:
    _preflight(raw)
    if len(page.layout)>12_000:
        raise VisualFallback("Page objects exceed the editable profile budget")
    mapper = page_box_mapper(page,geometry)
    items = []
    for item in page.layout:
        obj=page.process_object(item)
        bounds=mapper((obj["x0"],obj["top"],obj["x1"],obj["bottom"]))
        if (not all(map(isfinite,bounds)) or bounds[0]<0 or bounds[1]<0 or
                bounds[2]>geometry.width or bounds[3]>geometry.height):
            raise VisualFallback("Object extends beyond the visible page")
        if obj["object_type"]=="char":
            label=_label(obj,bounds,geometry.user_unit)
            last=items[-1] if items else None
            if isinstance(last,Label) and _same_line(last,label):
                items[-1]=Label((last.bounds[0],last.bounds[1],bounds[2],last.bounds[3]),last.text+label.text,
                                last.font,last.size,last.bold,last.italic,last.color)
                continue
            items.append(label)
        else:
            items.append(_drawing(obj,bounds,mapper,geometry.user_unit))
        if len(items)>800:
            raise VisualFallback("Slide exceeds 800 editable objects")
    return items
