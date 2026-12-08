"""Fill or flatten simple, flat AcroForm text fields with existing appearances."""
from dataclasses import dataclass
from math import isfinite
import re

from pypdf import PdfWriter
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject, StreamObject
from reportlab.pdfbase.pdfmetrics import stringWidth

from .native_pdf import inspect
from .pdf_edit import _written


@dataclass(frozen=True)
class TextField:
    name: str
    value: str
    page: int
    max_length: int
    required: bool


def _fields(reader):
    root = reader.root_object
    form = root.get("/AcroForm")
    if not form:
        raise ValueError("This PDF has no AcroForm")
    form = form.get_object()
    if (any(key in root for key in ("/Perms", "/OpenAction", "/AA", "/StructTreeRoot"))
            or any(key in form for key in ("/XFA", "/CO", "/SigFlags")) or
            "/JavaScript" in root.get("/Names", DictionaryObject()).get_object()):
        raise ValueError("Signed, scripted, XFA and tagged forms are outside this profile")
    if form.get("/NeedAppearances") is not None and form["/NeedAppearances"].value:
        raise ValueError("Form appearances require regeneration")
    refs = form.get("/Fields", ArrayObject()).get_object()
    if not 1 <= len(refs) <= 256:
        raise ValueError("Expected 1–256 flat text fields")
    field_ids = {ref.indirect_reference.idnum for ref in refs if ref.indirect_reference}
    result = {}
    seen = set()
    annotations = 0
    for page_number, page in enumerate(reader.pages, 1):
        if "/AA" in page:
            raise ValueError("Page actions are unsupported")
        annots = page.get("/Annots",ArrayObject()).get_object()
        annotations += len(annots)
        if annotations > 4096:
            raise ValueError("Form annotation budget exceeded")
        for ref in annots:
            field = ref.get_object()
            if field.get("/Subtype") != "/Widget":
                continue
            if (not ref.indirect_reference or ref.indirect_reference.idnum not in field_ids
                    or field.get("/FT") != "/Tx" or int(field.get("/Ff",0)) not in (0,2)
                    or int(field.get("/F",0)) != 4
                    or any(k in field for k in ("/AA","/A","/Parent","/Kids","/RV","/OC"))
                    or field.get("/MK",DictionaryObject()).get_object().get("/R",0)):
                raise ValueError("Only printable, single-line, editable text widgets are supported")
            name = field.get("/T")
            value = field.get("/V","")
            if not isinstance(name,str) or not name or len(name)>256 or name in result or not isinstance(value,str):
                raise ValueError("Field names and values must be unambiguous strings")
            length = int(field.get("/MaxLen",512))
            if length < 1 or len(value)>512:
                raise ValueError("Unsupported field length")
            ap = field.get("/AP")
            normal = ap.get_object().get("/N") if ap else None
            appearance = normal.get_object() if normal else None
            if (not isinstance(appearance,StreamObject) or appearance.get("/Subtype")!="/Form" or
                    tuple(appearance.get("/Matrix",[1,0,0,1,0,0]))!=(1,0,0,1,0,0)):
                raise ValueError("Field needs an unrotated normal appearance")
            for bounds in (field.get("/Rect",()),appearance.get("/BBox",())):
                if len(bounds)!=4 or not all(isfinite(float(v)) for v in bounds) or bounds[2]<=bounds[0] or bounds[3]<=bounds[1]:
                    raise ValueError("Invalid widget bounds")
            seen.add(ref.indirect_reference.idnum)
            result[name] = (TextField(name,value,page_number,min(length,512),bool(field.get("/Ff",0)&2)),field)
    if seen != field_ids or len(seen)!=len(refs):
        raise ValueError("Form fields must each have one visible page widget")
    return result


def inspect_fields(data: bytes) -> list[TextField]:
    reader = inspect(data)
    if "/AcroForm" not in reader.root_object:
        return []
    return [info for info,_ in _fields(reader).values()]


def _validate_text(form, field, info: TextField, value: str) -> None:
    if (not isinstance(value,str) or len(value)>info.max_length or (info.required and not value.strip())
            or any(ord(ch)<32 or ord(ch)>126 for ch in value)):
        raise ValueError("Enter printable ASCII within the field length limit")
    default = field.get("/DA",form.get("/DA",""))
    match = re.search(r"/([A-Za-z0-9]+)\s+([0-9]+(?:\.[0-9]+)?)\s+Tf\b",str(default))
    fonts = form.get("/DR",DictionaryObject()).get_object().get("/Font",DictionaryObject()).get_object()
    font = fonts.get("/"+match[1]) if match else None
    if not font or font.get_object().get("/BaseFont")!="/Helvetica":
        raise ValueError("Filling requires a supported Helvetica form font")
    point_size=float(match[2])
    left,bottom,right,top=map(float,field["/Rect"])
    if not 0<point_size<=top-bottom or stringWidth(value,"Helvetica",point_size)>right-left-4:
        raise ValueError("Value does not fit the field's font size and width")


def form_copy(data: bytes, values: dict[str,str], flatten: bool=False) -> bytes:
    reader = inspect(data)
    fields = _fields(reader)
    if not values and not flatten:
        raise ValueError("Choose a value to update")
    if len(values)>256 or not values.keys()<=fields.keys():
        raise ValueError("Unknown form field")
    for name,value in values.items():
        info,field=fields[name]
        _validate_text(reader.root_object["/AcroForm"],field,info,value)
    writer=PdfWriter(clone_from=reader)
    for number in sorted({fields[name][0].page for name in values}):
        changes={name:value for name,value in values.items() if fields[name][0].page==number}
        writer.update_page_form_field_values(writer.pages[number-1],changes,auto_regenerate=False)
    if flatten:
        for page in writer.pages:
            if "/Annots" not in page:
                continue
            resources=DictionaryObject(page.get("/Resources", DictionaryObject()).get_object())
            xobjects=DictionaryObject(resources.get("/XObject",DictionaryObject()).get_object())
            kept=ArrayObject()
            commands=[]
            for ref in page["/Annots"]:
                widget=ref.get_object()
                if widget.get("/Subtype")!="/Widget":
                    kept.append(ref)
                    continue
                normal=widget["/AP"].raw_get("/N")
                x,y,r,t=map(float,widget["/Rect"])
                a,b,c,d=map(float,normal.get_object()["/BBox"])
                sx,sy=(r-x)/(c-a),(t-y)/(d-b)
                index=len(xobjects)
                while (key:=NameObject(f"/AzeoField{index}")) in xobjects:
                    index+=1
                xobjects[key]=normal
                commands.append(f"q {sx:.9f} 0 0 {sy:.9f} {x-a*sx:.9f} {y-b*sy:.9f} cm {key} Do Q\n")
            if commands:
                # Restore default graphics state before painting the visible widgets.
                original=page.get_contents()
                stream=DecodedStreamObject()
                stream.set_data(b"q\n"+(original.get_data() if original is not None else b"")+b"\nQ\n"+"".join(commands).encode())
                resources[NameObject("/XObject")]=xobjects
                page[NameObject("/Resources")]=resources
                page[NameObject("/Contents")]=writer._add_object(stream)
                page[NameObject("/Annots")]=kept
        del writer.root_object["/AcroForm"]
    return _written(writer)
