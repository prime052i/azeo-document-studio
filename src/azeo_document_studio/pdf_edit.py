"""Non-destructive page edits. Viewer rectangles use fractions of the displayed crop."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import isfinite
from typing import Literal, Mapping

from pypdf import PageObject, PdfReader, PdfWriter
from pypdf.annotations import Highlight, Text
from pypdf.generic import (ArrayObject, DictionaryObject, FloatObject, NameObject,
                           RectangleObject, TextStringObject)

from .pdf_layers import LayerEdit, set_visibility
from .pdf_objects import ObjectEdit, replace_object
from .document_model import Box, PageGeometry
from .native_pdf import MAX_BYTES, MAX_PAGES, inspect


class ReadOnlyPdf(ValueError):
    """An editable copy would invalidate a form or signature."""


class UnsupportedCatalog(ValueError):
    """A page assembly would discard existing document structures."""


@dataclass(frozen=True)
class Rotate:
    page: int
    degrees: int


@dataclass(frozen=True)
class RegionEdit:
    kind: Literal["crop", "note", "highlight"]
    page: int
    rect: Box
    text: str = ""


@dataclass(frozen=True)
class Arrange:
    pages: tuple[int, ...]


@dataclass(frozen=True)
class Merge:
    """Append a second document, retaining the primary document's metadata."""


@dataclass(frozen=True)
class Recognize:
    language: str


@dataclass(frozen=True)
class FormEdit:
    values: dict[str,str]
    flatten: bool


@dataclass(frozen=True)
class ReviewEdit:
    operation: str
    text: str
    pages: str


Edit = LayerEdit | FormEdit | ReviewEdit | Rotate | RegionEdit | Arrange | Merge | Recognize | ObjectEdit


def parse_edit(spec: Mapping[str, object]) -> Edit:
    kind = spec.get("kind")
    if kind == "layer" and set(spec) == {"kind","layer_id","visible"}:
        if isinstance(spec["layer_id"], str) and len(spec["layer_id"]) <= 100 and type(spec["visible"]) is bool:
            return LayerEdit(spec["layer_id"], spec["visible"])
        raise ValueError("Invalid layer edit")
    if kind == "form" and set(spec)=={"kind","values","flatten"}:
        values=spec["values"]
        if (isinstance(values,dict) and len(values)<=256 and type(spec["flatten"]) is bool
                and all(isinstance(k,str) and isinstance(v,str) for k,v in values.items())):
            return FormEdit(values,spec["flatten"])
        raise ValueError("Invalid form values")
    if kind == "review" and set(spec)=={"kind","operation","text","pages"} and all(isinstance(v,str) for v in spec.values()):
        return ReviewEdit(spec["operation"],spec["text"],spec["pages"])
    if kind == "ocr" and set(spec) == {"kind", "language"}:
        from .ocr_models import LANGUAGES
        language = spec["language"]
        if not isinstance(language, str) or language not in LANGUAGES:
            raise ValueError("Choose a supported OCR language")
        return Recognize(language)
    if kind == "merge" and set(spec) == {"kind"}:
        return Merge()
    if kind == "arrange" and set(spec) == {"kind", "pages"}:
        pages = spec["pages"]
        if isinstance(pages, list) and 0 < len(pages) <= MAX_PAGES and all(type(p) is int for p in pages):
            return Arrange(tuple(pages))
    page = spec.get("page")
    if type(page) is not int:
        raise ValueError("A valid page index is required")
    if kind in ("text-object", "image-object", "rectangle-object", "reflow-object"):
        key = spec.get("object_id")
        if not isinstance(key, str) or len(key)>100:
            raise ValueError("Choose an object on the current page")
        if kind == "text-object" and set(spec)=={"kind","page","object_id","text"} and isinstance(spec["text"],str):
            return ObjectEdit(kind, page, key, text=spec["text"])
        rect = spec.get("rect")
        if (kind == "reflow-object" and set(spec) == {"kind","page","object_id","text","rect"}
                and isinstance(spec["text"],str) and isinstance(rect,list) and len(rect)==4
                and all(type(n) in (float,int) for n in rect)):
            return ObjectEdit(kind, page, key, text=spec["text"], rect=tuple(rect))
        if (kind in ("image-object","rectangle-object") and set(spec)=={"kind","page","object_id","rect"} and isinstance(rect,list)
                and len(rect)==4 and all(type(n) in (float,int) for n in rect)):
            return ObjectEdit(kind, page, key, rect=tuple(rect))
        raise ValueError("Invalid object edit")
    if kind == "rotate" and set(spec) == {"kind", "page", "degrees"} and type(spec["degrees"]) is int:
        return Rotate(page, spec["degrees"])
    if kind in ("crop", "note", "highlight") and set(spec) <= {"kind", "page", "rect", "text"}:
        box = spec.get("rect")
        text = spec.get("text", "")
        if (isinstance(box, list) and len(box) == 4 and all(type(v) in (float, int) for v in box)
                and isinstance(text, str)):
            return RegionEdit(kind, page, tuple(box), text)
    raise ValueError("Invalid PDF edit")


def _editable(data: bytes) -> PdfReader:
    reader = inspect(data)
    if "/Perms" in reader.root_object or "/AcroForm" in reader.root_object:
        raise ReadOnlyPdf("Forms and signed PDFs are read-only in the page editor")
    for page in reader.pages:
        if "/Annots" not in page:
            continue
        annotations = page["/Annots"]
        if not isinstance(annotations, ArrayObject):
            raise ValueError("Invalid page annotations")
        for ref in annotations:
            ann = ref.get_object()
            if not isinstance(ann, DictionaryObject):
                raise ValueError("Invalid PDF annotation")
            if ann.get("/Subtype") == "/Widget" or ann.get("/FT") == "/Sig":
                raise ReadOnlyPdf("Forms and signed PDFs are read-only in the page editor")
    return reader


def _assembly_catalog(reader: PdfReader) -> None:
    # append() remaps local outlines and page annotations. Other catalog trees
    # can reference page identities that change when a subset is selected.
    handled = {"/Type", "/Pages", "/Outlines", "/PageMode", "/PageLayout", "/Lang",
               "/ViewerPreferences", "/Metadata", "/Version"}
    if reader.root_object.keys() - handled:
        raise UnsupportedCatalog("This PDF contains catalog features the page organizer cannot preserve")
    if "/Outlines" in reader.root_object:
        # append() imports navigable local destinations. Refuse unsupported actions.
        pending = list(reader.outline)
        total = 0
        while pending:
            item = pending.pop()
            total += 1
            if total > 10_000:
                raise ValueError("Outline exceeds page editor limits")
            if isinstance(item, list):
                pending.extend(item)
            else:
                target = reader.get_destination_page_number(item)
                if target is None or target < 0:
                    raise UnsupportedCatalog("The organizer requires local bookmark destinations")


def _original_rect(page: PageObject, rect: Box, note: bool = False) -> RectangleObject:
    if (len(rect) != 4 or not all(type(n) in (float, int) and 0 <= n <= 1 and isfinite(n) for n in rect)
            or not (0 <= rect[0] < rect[2] <= 1 and 0 <= rect[1] < rect[3] <= 1)):
        raise ValueError("Choose a nonempty region inside the displayed page")
    geometry = PageGeometry.from_pdf(tuple(map(float, page.mediabox)), tuple(map(float, page.cropbox)),
                                     page.rotation, float(page.user_unit))
    x0, y0 = geometry.pdf_to_page.pdf_point(rect[0] * geometry.width, rect[1] * geometry.height)
    right, bottom = rect[2] * geometry.width, rect[3] * geometry.height
    if note:
        # PDF readers display Text annotations as fixed icons. Anchor the icon to
        # the selected display corner before converting back to the rotated page.
        side = 20 * geometry.user_unit
        right = min(geometry.width, rect[0] * geometry.width + side)
        bottom = min(geometry.height, rect[1] * geometry.height + side)
    x1, y1 = geometry.pdf_to_page.pdf_point(right, bottom)
    return RectangleObject((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))


class _Output(BytesIO):
    def write(self, data: bytes) -> int:
        if self.tell() + len(data) > MAX_BYTES:
            raise ValueError("Edited PDF exceeds 50 MiB")
        return super().write(data)


def _selection(reader: PdfReader, indices: tuple[int, ...]) -> PdfWriter:
    if (not indices or len(indices) > MAX_PAGES
            or any(type(i) is not int or not 0 <= i < len(reader.pages) for i in indices)):
        raise ValueError("Choose existing pages in output order")
    _assembly_catalog(reader)
    writer = PdfWriter()
    writer.pdf_header = reader.pdf_header
    writer.append(reader, pages=list(indices), import_outline=True)
    # add_metadata coerces PDF names such as /Trapped into strings.
    # Clone the Info dictionary with its original PDF scalar and reference types.
    if "/Info" in reader.trailer:
        writer._info = reader.trailer["/Info"].clone(writer)
    else:
        writer._info = None
    for key in ("/PageMode", "/PageLayout", "/Lang", "/ViewerPreferences", "/Metadata", "/Version"):
        if key in reader.root_object:
            writer.root_object[NameObject(key)] = reader.root_object.raw_get(key).clone(writer)
    return writer


def _written(writer: PdfWriter) -> bytes:
    output = _Output()
    writer.write(output)
    return output.getvalue()


def manipulate(data: bytes, indices: list[int], rotation: int = 0) -> bytes:
    """The browser organize contract allows repeated pages and a common rotation."""
    if rotation not in (0, 90, 180, 270):
        raise ValueError("Invalid page rotation")
    writer = _selection(_editable(data), tuple(indices))
    if rotation:
        for page in writer.pages:
            page.rotate(rotation)
    return _written(writer)


def _edit_page(writer: PdfWriter, edit: Rotate | RegionEdit) -> None:
    if type(edit.page) is not int or not 0 <= edit.page < len(writer.pages):
        raise ValueError("Page is outside the document")
    page = writer.pages[edit.page]
    if isinstance(edit, Rotate):
        if edit.degrees not in (-90, 90, 180, 270):
            raise ValueError("Rotation must be a quarter turn")
        page.rotate(edit.degrees)
    else:
        rect = _original_rect(page, edit.rect, note=edit.kind == "note")
        if len(edit.text) > 4096:
            raise ValueError("Annotation exceeds 4096 characters")
        if edit.kind == "crop":
            page.cropbox = rect
        elif edit.kind == "note":
            if not edit.text.strip():
                raise ValueError("Enter a note")
            writer.add_annotation(edit.page, Text(rect=rect, text=edit.text, flags=4))
        elif edit.kind == "highlight":
            x0, y0, x1, y1 = rect
            quad = ArrayObject(FloatObject(v) for v in (x0, y1, x1, y1, x0, y0, x1, y0))
            mark = Highlight(rect=rect, quad_points=quad, highlight_color="FFCF32", printing=True)
            if edit.text:
                mark[NameObject("/Contents")] = TextStringObject(edit.text)
            writer.add_annotation(edit.page, mark)
        else:
            raise ValueError("Unknown region edit")


def apply_edit(data: bytes, edit: Edit, additional: bytes | None = None) -> bytes:
    if additional is not None and not isinstance(edit, Merge):
        raise ValueError("Only merge accepts a second document")
    if isinstance(edit,FormEdit):
        from .pdf_forms import form_copy
        return form_copy(data,edit.values,edit.flatten)
    if isinstance(edit,ReviewEdit):
        from .pdf_review import review_copy
        return review_copy(data,edit.operation,edit.text,edit.pages)
    if isinstance(edit, Recognize):
        from .ocr_pdf import searchable_copy
        return searchable_copy(data, edit.language).pdf
    reader = _editable(data)
    if isinstance(edit, Arrange):
        if len(edit.pages) != len(set(edit.pages)):
            raise ValueError("Choose distinct pages")
        return _written(_selection(reader, edit.pages))
    writer = PdfWriter(clone_from=reader)
    if isinstance(edit, LayerEdit):
        set_visibility(writer.root_object, sha256(data).hexdigest(), edit)
    elif isinstance(edit, ObjectEdit):
        if "/StructTreeRoot" in reader.root_object:
            raise ValueError("Tagged documents require a structure-aware object editor")
        if not 0 <= edit.page < len(writer.pages):
            raise ValueError("Page is outside the document")
        replace_object(writer.pages[edit.page],sha256(data).hexdigest(),edit)
    elif isinstance(edit, Merge):
        if additional is None:
            raise ValueError("Select a second open PDF")
        second = _editable(additional)
        if len(reader.pages) + len(second.pages) > MAX_PAGES:
            raise ValueError("Combined PDF exceeds 100 pages")
        _assembly_catalog(second)
        writer.append(second, import_outline=True)
    else:
        _edit_page(writer, edit)
    return _written(writer)
