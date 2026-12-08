"""Default visibility for plain optional-content groups. XFA packets stay opaque."""
from dataclasses import dataclass
from hashlib import sha256

from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject, TextStringObject

from .native_pdf import inspect


@dataclass(frozen=True)
class LayerEdit:
    layer_id: str
    visible: bool


@dataclass(frozen=True)
class Layer:
    id: str
    name: str
    visible: bool


def _groups(root):
    catalog = root.get("/OCProperties")
    if catalog is None:
        return [], None
    catalog = catalog.get_object()
    if not isinstance(catalog, DictionaryObject) or set(catalog) - {"/OCGs", "/D"}:
        raise ValueError("Alternate or unsupported layer configurations are read-only")
    config = catalog.get("/D")
    config = config.get_object() if config is not None else None
    if not isinstance(config, DictionaryObject) or set(config) - {
        "/Name", "/Creator", "/BaseState", "/ON", "/OFF", "/Order", "/ListMode", "/Intent"
    } or config.get("/Intent", "/View") != "/View" or config.get("/BaseState", "/ON") not in {"/ON", "/OFF"}:
        raise ValueError("This layer policy requires a more advanced editor")
    refs = catalog.get("/OCGs")
    refs = refs.get_object() if refs is not None else None
    if not isinstance(refs, ArrayObject) or not 1 <= len(refs) <= 256:
        raise ValueError("Expected 1–256 optional-content groups")
    known = set()
    for ref in refs:
        if not isinstance(ref, IndirectObject) or ref in known:
            raise ValueError("Invalid or duplicate layer reference")
        group = ref.get_object()
        if (not isinstance(group, DictionaryObject) or group.get("/Type") != "/OCG"
                or set(group) - {"/Type", "/Name", "/Intent"} or group.get("/Intent", "/View") != "/View"
                or not isinstance(group.get("/Name"), TextStringObject) or not 1 <= len(group["/Name"]) <= 256):
            raise ValueError("This optional-content group is outside the editable subset")
        known.add(ref)
    explicit = set()
    for key in ("/ON", "/OFF"):
        values = config.get(key, ArrayObject()).get_object()
        if not isinstance(values, ArrayObject) or len(values) > len(refs):
            raise ValueError("Invalid layer visibility list")
        for ref in values:
            if not isinstance(ref, IndirectObject) or ref not in known or ref in explicit:
                raise ValueError("Conflicting or unknown layer state")
            explicit.add(ref)
    return refs, config


def catalog_info(data: bytes) -> dict:
    root = inspect(data).root_object
    form = root.get("/AcroForm")
    if form is not None and "/XFA" in form.get_object():
        return {"xfa": True, "layers": [], "message": "XFA form is read-only. Packet scripts and dynamic layout are unsupported."}
    if "/AcroForm" in root or "/Perms" in root:
        return {"xfa": False, "layers": [], "message": "Forms and signed documents are read-only in the layer editor."}
    refs, config = _groups(root)
    digest = sha256(data).hexdigest()
    layers = []
    for i, ref in enumerate(refs):
        visible = config.get("/BaseState", "/ON") == "/ON"
        if ref in config.get("/ON", ArrayObject()).get_object():
            visible = True
        if ref in config.get("/OFF", ArrayObject()).get_object():
            visible = False
        layers.append(Layer(f"{digest}-{i}", str(ref.get_object()["/Name"]), visible))
    return {"xfa": False, "layers": layers, "message": "" if layers else "This document has no optional-content groups."}


def set_visibility(root, digest: str, edit: LayerEdit) -> None:
    refs, config = _groups(root)
    ref = next((ref for i, ref in enumerate(refs) if edit.layer_id == f"{digest}-{i}"), None)
    if ref is None:
        raise ValueError("The selected layer changed or is unavailable")
    for key, enabled in (("/ON", edit.visible), ("/OFF", not edit.visible)):
        values = ArrayObject(r for r in config.get(key, ArrayObject()).get_object() if r != ref)
        if enabled:
            values.append(ref)
        config[NameObject(key)] = values
