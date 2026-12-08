"""Preserve eligible JPEG resource bytes alongside a rendered figure, with document-wide limits."""
from base64 import a85decode
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

from PIL import Image, UnidentifiedImageError

MAX_SOURCE_BYTES = 16 * 1024 * 1024
MAX_ENCODED_INPUT = 8 * 1024 * 1024
MAX_DECODE_PIXELS = 48_000_000


@dataclass(frozen=True)
class Jpeg:
    data: bytes
    width: int
    height: int


class SourceImages:
    def __init__(self) -> None:
        self.files: dict[str, Jpeg] = {}
        self._objects: dict[tuple[int, int], str | None] = {}
        self._remaining = MAX_SOURCE_BYTES
        self._pixels = MAX_DECODE_PIXELS

    def record(self, image: dict) -> str | None:
        stream = image["stream"]
        if stream.objid is None:
            return None
        key = stream.objid, stream.genno
        if key not in self._objects:
            self._objects[key] = self._jpeg(image)
        return self._objects[key]

    def _jpeg(self, image: dict) -> str | None:
        stream = image["stream"]
        if any(k in stream.attrs for k in ("SMask", "Mask", "Decode", "DecodeParms")) or image["imagemask"]:
            return None
        if getattr(stream.attrs.get("ColorSpace"), "name", None) not in {"DeviceRGB", "DeviceGray"}:
            return None
        filters = stream.attrs.get("Filter", [])
        if not isinstance(filters, list):
            filters = [filters]
        names = [getattr(f, "name", None) for f in filters]
        if names not in (["DCTDecode"], ["ASCII85Decode", "DCTDecode"]):
            return None
        raw = stream.get_rawdata()
        if not raw or len(raw) > MAX_ENCODED_INPUT or not self._remaining:
            return None
        if names[0] == "ASCII85Decode":
            if not raw.rstrip().endswith(b"~>"):
                return None
            try:
                raw = a85decode(raw.rstrip(), adobe=True)
            except ValueError:
                return None
        if not raw.startswith(b"\xff\xd8") or not raw.endswith(b"\xff\xd9") or len(raw) > self._remaining:
            return None
        digest = sha256(raw).hexdigest()
        if digest in self.files:
            return digest
        try:
            with Image.open(BytesIO(raw), formats=("JPEG",)) as source:
                width, height = source.size
                if (source.size != tuple(image["srcsize"]) or source.mode not in {"RGB", "L"}
                        or width * height > min(self._pixels, 12_000_000)):
                    return None
                self._pixels -= width * height
                source.load()
        except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
            return None  # The region still has its rendered page crop.
        self.files[digest] = Jpeg(raw, width, height)
        self._remaining -= len(raw)
        return digest
