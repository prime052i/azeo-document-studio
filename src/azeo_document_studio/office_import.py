"""Read the main text of transitional Office Open XML packages without activation."""
from contextlib import contextmanager
from dataclasses import dataclass
from io import BytesIO
import posixpath
import re
import string
from urllib.parse import unquote
from zipfile import BadZipFile, ZIP_DEFLATED, ZIP_STORED, ZipFile

from lxml import etree

OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"
TYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
RID = "{" + OFFICE + "}id"
MAX_TEXT = 200_000
MAIN_TYPES = {
    "docx": "wordprocessingml.document.main+xml",
    "xlsx": "spreadsheetml.sheet.main+xml",
    "pptx": "presentationml.presentation.main+xml",
}


def literal(value: str) -> str:
    """Escape source strings before placing them in Markdown paragraphs or cells."""
    if len(value) > MAX_TEXT:
        raise ValueError("Imported text exceeds the editor limit")
    return "".join("\\" + ch if ch in string.punctuation else ch for ch in value)


@dataclass(frozen=True)
class OfficeDraft:
    text: str
    source_format: str


class Reader:
    def __init__(self, archive: ZipFile):
        self.archive = archive
        self.sections: list[str] = []
        self.size = 0
        self.external = False
        self.xml_bytes = 0
        self.xml_parts = 0

    def xml(self, name: str) -> etree._Element:
        try:
            size = self.archive.getinfo(name).file_size
            self.xml_bytes += size
            self.xml_parts += 1
            if self.xml_bytes > 64 * 1024 * 1024 or self.xml_parts > 2048:
                raise ValueError("Office references exceed the read budget")
            raw = self.archive.read(name)
        except KeyError as exc:
            raise ValueError("Office package is missing a referenced part") from exc
        parser = etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True,
                                 huge_tree=False, remove_comments=True, remove_pis=True)
        root = etree.fromstring(raw, parser)
        if root.getroottree().docinfo.doctype:
            raise ValueError("XML declarations with a document type are unsupported")
        return root

    def add(self, section: str) -> None:
        self.size += len(section) + 2
        if self.size > MAX_TEXT:
            raise ValueError("Imported Markdown exceeds the editor limit")
        self.sections.append(section)

    def relations(self, part: str) -> dict[str, tuple[str, str]]:
        folder, leaf = posixpath.split(part)
        path = posixpath.join(folder, "_rels", leaf + ".rels")
        if path not in self.archive.NameToInfo:
            return {}
        root = self.xml(path)
        if root.tag != f"{{{PACKAGE}}}Relationships":
            raise ValueError("Invalid package relationships")
        result = {}
        for rel in root.findall(f"{{{PACKAGE}}}Relationship"):
            target = rel.get("Target", "")
            if rel.get("TargetMode") == "External":
                self.external = True
                continue
            if not target or any(ch in target for ch in "\\?#:%"):
                continue
            name = posixpath.normpath(posixpath.join(folder, target)).lstrip("/")
            key = rel.get("Id", "")
            if not key or key in result or name.startswith("../"):
                raise ValueError("Invalid internal Office reference")
            result[key] = (rel.get("Type", ""), name)
        return result


@contextmanager
def package(data: bytes):
    if len(data) > 32 * 1024 * 1024:
        raise ValueError("Office input exceeds 32 MiB")
    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > 2048 or sum(i.file_size for i in entries) > 64 * 1024 * 1024:
                raise ValueError("Office package exceeds its expansion budget")
            names = set()
            for item in entries:
                name = unquote(item.filename).lower()
                components = name.rstrip("/").split("/")
                if (name in names or any(p in {"", ".", ".."} for p in components)
                        or "\\" in name or ":" in name or item.flag_bits & 1
                        or item.compress_type not in {ZIP_DEFLATED, ZIP_STORED}
                        or item.file_size > 16 * 1024 * 1024):
                    raise ValueError("Unsupported Office package entry")
                if any(p in {"activex", "embeddings", "macrosheets"} for p in components) or "vbaproject" in name:
                    raise ValueError("Office macros and embedded objects are unsupported")
                names.add(name)
            yield Reader(archive)
    except (BadZipFile, etree.XMLSyntaxError) as exc:
        raise ValueError("Malformed Office package or XML") from exc


def relation_target(relations: dict, key: str | None, kind: str) -> str:
    relation, target = relations.get(key, ("", ""))
    if relation != OFFICE + "/" + kind:
        raise ValueError("Unsupported or missing Office part relationship")
    return target


def rich_text(node: etree._Element, ns: str) -> str:
    return "".join(t.text or "" for t in node.iter(ns + "t"))


def word_paragraph(node: etree._Element) -> str:
    pieces = []
    for child in node.iter():
        if child.tag == W + "t":
            pieces.append(child.text or "")
        elif child.tag in {W + "br", W + "cr"}:
            pieces.append("\n")
        elif child.tag == W + "tab":
            pieces.append("\t")
    # Escape every source line separately so a line break cannot start new markup.
    return "  \n".join(literal(line) for line in "".join(pieces).split("\n"))


def word(reader: Reader, root: etree._Element) -> None:
    body = root.find(W + "body")
    if root.tag != W + "document" or body is None:
        raise ValueError("Unsupported Word document")
    for block in body:
        if block.tag == W + "p":
            content = word_paragraph(block)
            style = block.find(f"{W}pPr/{W}pStyle")
            match = re.fullmatch(r"Heading([1-6])", style.get(W + "val", "")) if style is not None else None
            if content:
                reader.add(("#" * int(match[1]) + " " if match else "") + content)
        elif block.tag == W + "tbl":
            reader.add("**Table**")
            for row_number, row in enumerate(block.findall(W + "tr"), 1):
                for column, cell in enumerate(row.findall(W + "tc"), 1):
                    paras = [word_paragraph(p) for p in cell.iter(W + "p")]
                    reader.add(f"**Row {row_number}, cell {column}**  \n" + "\n\n".join(paras))
        elif block.tag != W + "sectPr":
            reader.add("*Additional Word block omitted. Refer to the original.*")


def sheets(reader: Reader, root: etree._Element, relations: dict) -> None:
    if root.tag != S + "workbook":
        raise ValueError("Unsupported Excel workbook")
    strings = []
    for kind, target in relations.values():
        if kind == OFFICE + "/sharedStrings":
            strings = [rich_text(si, S) for si in reader.xml(target).findall(S + "si")]
    for sheet in root.findall(f"{S}sheets/{S}sheet"):
        reader.add("## " + literal(sheet.get("name", "Worksheet")))
        source = reader.xml(relation_target(relations, sheet.get(RID), "worksheet"))
        if source.tag != S + "worksheet":
            raise ValueError("Unsupported Excel sheet type")
        for cell in source.iterfind(f"{S}sheetData/{S}row/{S}c"):
            addr = cell.get("r", "")
            if not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,6}", addr):
                raise ValueError("Worksheet lacks a supported cell address")
            value = cell.findtext(S + "v", "")
            if cell.get("t") == "s":
                if not value.isascii() or not value.isdecimal() or len(value)>8 or int(value)>=len(strings):
                    raise ValueError("Invalid shared Excel string")
                value = strings[int(value)]
            elif cell.get("t") == "inlineStr":
                value = rich_text(cell, S)
            formula = cell.find(S + "f")
            if formula is not None:
                expression = literal("=" + formula.text) if formula.text else "(shared formula reference)"
                reader.add(f"**{addr}** formula {expression}  \nCached value: " + (literal(value) or "(unavailable)"))
            elif value:
                reader.add(f"**{addr}**  \n" + literal(value))


def slides(reader: Reader, root: etree._Element, relations: dict) -> None:
    if root.tag != P + "presentation":
        raise ValueError("Unsupported PowerPoint presentation")
    for number, slide in enumerate(root.findall(f"{P}sldIdLst/{P}sldId"), 1):
        part = relation_target(relations, slide.get(RID), "slide")
        reader.add(f"## Slide {number}")
        for paragraph in reader.xml(part).iter(A + "p"):
            value = "".join((node.text or "") if node.tag == A + "t" else "\n" for node in paragraph.iter()
                            if node.tag in {A + "t", A + "br"})
            if value:
                reader.add(literal(value))
        for kind, target in reader.relations(part).values():
            if kind == OFFICE + "/notesSlide":
                for shape in reader.xml(target).iter(P + "sp"):
                    placeholder = shape.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
                    if placeholder is not None and placeholder.get("type") == "body":
                        reader.add("**Speaker notes**")
                        for paragraph in shape.iter(A + "p"):
                            if value := rich_text(paragraph, A):
                                reader.add(literal(value))


def import_office(data: bytes, extension: str) -> OfficeDraft:
    if extension not in MAIN_TYPES:
        raise ValueError("Choose a DOCX, XLSX or PPTX file")
    with package(data) as reader:
        manifest = reader.xml("[Content_Types].xml")
        if manifest.tag != f"{{{TYPES}}}Types":
            raise ValueError("Invalid Office content types")
        for entry in manifest:
            value = entry.get("ContentType", "").lower()
            if any(kind in value for kind in ("macroenabled", "vbaproject", "activex", "oleobject", "macrosheet")):
                raise ValueError("Office macros and embedded objects are unsupported")
        roots = [name for kind, name in reader.relations("").values() if kind == OFFICE + "/officeDocument"]
        if len(roots) != 1:
            raise ValueError("Office package needs one main document")
        part = roots[0]
        expected = "application/vnd.openxmlformats-officedocument." + MAIN_TYPES[extension]
        if not any(entry.get("PartName") == "/" + part and entry.get("ContentType") == expected for entry in manifest):
            raise ValueError("Office document type does not match the filename")
        root = reader.xml(part)
        relations = reader.relations(part)
        if extension == "docx":
            word(reader, root)
        elif extension == "xlsx":
            sheets(reader, root, relations)
        else:
            slides(reader, root, relations)
        reader.add("*Text import. Review the original for layout, graphics, formatting, annotations and other objects.*")
        if reader.external:
            reader.add("*External references were left inactive.*")
        return OfficeDraft("\n\n".join(reader.sections) + "\n", extension)
