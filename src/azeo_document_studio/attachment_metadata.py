"""Enumerate bounded PDF file specifications. Payload streams are never opened."""
from collections.abc import Iterator
from typing import TypedDict

from pypdf import PdfReader
from pypdf.generic import DictionaryObject, IndirectObject, NullObject, TextStringObject


class Attachment(TypedDict):
    id: str
    name: str | None
    description: str | None
    relationship: str | None
    embedded: bool
    locations: list[str]


def _dict(obj: object) -> DictionaryObject:
    resolved = obj.get_object() if isinstance(obj, IndirectObject) else obj
    if not isinstance(resolved, DictionaryObject):
        raise ValueError("Invalid attachment dictionary")
    return resolved


def _array(obj: object, limit: int) -> list:
    if isinstance(obj, IndirectObject):
        obj = obj.get_object()
    if isinstance(obj, NullObject):
        return []
    if not isinstance(obj, list) or len(obj) > limit:
        raise ValueError("Invalid or oversized attachment array")
    return obj


def _entries(reader: PdfReader) -> Iterator[tuple[object, str, str | None]]:
    catalog = reader.trailer["/Root"]
    names = catalog.get("/Names")
    if names is not None and not isinstance(names, NullObject):
        tree = _dict(names).get("/EmbeddedFiles")
        nodes = [tree] if tree is not None else []
        visited = set()
        while nodes:
            raw = nodes.pop()
            node = _dict(raw)
            key = id(node)
            if key in visited or len(visited) >= 512:
                raise ValueError("Repeated or oversized attachment name tree")
            visited.add(key)
            children = _array(node.get("/Kids", []), 512)
            if len(nodes) + len(children) > 512:
                raise ValueError("Attachment name tree exceeds node limit")
            nodes.extend(reversed(children))
            pairs = _array(node.get("/Names", []), 512)
            if len(pairs) % 2:
                raise ValueError("Incomplete attachment name pair")
            for i in range(0, len(pairs), 2):
                label = pairs[i]
                yield pairs[i+1], "document_names", str(label) if isinstance(label, TextStringObject) else None
    for target in _array(catalog.get("/AF", []), 256):
        yield target, "document_associated", None
    for page_num, page in enumerate(reader.pages, 1):
        for target in _array(page.get("/AF", []), 256):
            yield target, f"page_{page_num}_associated", None
        for annotation in _array(page.get("/Annots", []), 4096):
            annot = _dict(annotation)
            if annot.get("/Subtype") == "/FileAttachment" and "/FS" in annot:
                yield annot.get("/FS"), f"page_{page_num}_annotation", None


def _field(spec: DictionaryObject, name: str) -> str | None:
    value = spec.get(name)
    if isinstance(value, IndirectObject):
        value = value.get_object()
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > 4096:
        raise ValueError("Unsupported attachment metadata string")
    return str(value)


def collect(reader: PdfReader) -> list[Attachment]:
    results: dict[int, Attachment] = {}
    for index, (raw, location, label) in enumerate(_entries(reader)):
        if index >= 1024:
            raise ValueError("Attachment reference limit exceeded")
        spec = _dict(raw)
        key = id(spec)
        if key not in results:
            if len(results) >= 256:
                raise ValueError("Attachment metadata limit exceeded")
            name = _field(spec, "/UF") or _field(spec, "/F") or label
            if name and len(name) > 4096:
                raise ValueError("Attachment name exceeds length limit")
            results[key] = Attachment(id=f"a{len(results)+1}", name=name,
                                      description=_field(spec, "/Desc"), relationship=_field(spec, "/AFRelationship"),
                                      embedded="/EF" in spec, locations=[])
        if location not in results[key]["locations"]:
            results[key]["locations"].append(location)
    return list(results.values())
