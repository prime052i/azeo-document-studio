"""Native PDF geometry and document contracts. Serialized page numbers are one-based."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite
from typing import TYPE_CHECKING, NamedTuple, TypedDict

if TYPE_CHECKING:
    from .attachment_metadata import Attachment
    from .equations import Equation
    from .figure_regions import Figure
    from .source_images import SourceImages
    from .table_grid import Grid

SCHEMA_VERSION = "1.0.0"
Box = tuple[float, float, float, float]


class Affine(NamedTuple):
    """Quarter-turn page transform in PDF [a, b, c, d, e, f] order."""

    a: float
    b: float
    c: float
    d: float
    e: float
    f: float

    def point(self, x: float, y: float) -> tuple[float, float]:
        return self.a * x + self.c * y + self.e, self.b * x + self.d * y + self.f

    def pdf_point(self, x: float, y: float) -> tuple[float, float]:
        # A quarter turn and uniform scaling leave one nonzero entry in each row.
        if self.a:
            return (x - self.e) / self.a, (y - self.f) / self.d
        return (y - self.f) / self.b, (x - self.e) / self.c

    def box(self, box: Box) -> Box:
        # Page transforms are quarter turns, so opposite corners bound the result.
        x0, y0 = self.point(box[0], box[1])
        x1, y1 = self.point(box[2], box[3])
        return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)


@dataclass(frozen=True)
class PageGeometry:
    media_box: Box
    crop_box: Box
    rotation: int
    user_unit: float
    width: float
    height: float
    pdf_to_page: Affine

    @classmethod
    def from_pdf(cls, media: Box, crop: Box, rotation: int, unit: float) -> PageGeometry:
        if not all(map(isfinite, (*media, *crop, unit))) or not 0 < unit <= 75000:
            raise ValueError("Invalid PDF page boxes or user unit")
        left, bottom = max(media[0], crop[0]), max(media[1], crop[1])
        right, top = min(media[2], crop[2]), min(media[3], crop[3])
        if right <= left or top <= bottom:
            raise ValueError("PDF page has no usable media/crop intersection")
        rotation %= 360
        matrices = {
            0: (1, 0, 0, -1, -left, top),
            90: (0, 1, 1, 0, -bottom, -left),
            180: (-1, 0, 0, 1, right, -bottom),
            270: (0, -1, -1, 0, top, right),
        }
        if rotation not in matrices:
            raise ValueError("PDF page rotation must be a multiple of 90 degrees")
        matrix = Affine(*(value * unit for value in matrices[rotation]))
        _, _, width, height = matrix.box((left, bottom, right, top))
        if not all(map(isfinite, (*matrix, width, height))) or min(width, height) <= 0:
            raise ValueError("PDF page geometry exceeds coordinate range")
        return cls(media, crop, rotation, unit, width, height, matrix)


class LegacyPage(TypedDict):
    page: int
    text: str
    tables: list[list[list[str]]]
    image_objects: int
    warnings: list[str]


@dataclass(frozen=True)
class NativeLine:
    id: str
    bbox: Box
    text: str
    text_start: int


@dataclass(frozen=True)
class NativeTable:
    id: str
    bbox: Box
    rows: list[list[str]]
    grid: Grid | None = None


@dataclass
class NativePage:
    number: int
    geometry: PageGeometry
    text: str
    lines: list[NativeLine]
    tables: list[NativeTable]
    image_objects: int
    equations: list[Equation] = field(default_factory=list)
    equation_warnings: list[str] = field(default_factory=list)
    figures: list[Figure] = field(default_factory=list)
    figure_warnings: list[str] = field(default_factory=list)
    original_images: dict[str, str] = field(default_factory=dict)

    def legacy(self) -> LegacyPage:
        return LegacyPage(page=self.number, text=self.text, tables=[t.rows for t in self.tables],
                          image_objects=self.image_objects,
                          warnings=[] if self.text.strip() else ["No native text; OCR required"])


@dataclass
class NativeDocument:
    source_sha256: str
    pages: list[NativePage]
    attachments: list[Attachment] | None = None
    attachment_warnings: list[str] = field(default_factory=list)
    image_sources: SourceImages | None = None

    def legacy_pages(self) -> list[LegacyPage]:
        return [p.legacy() for p in self.pages]


@dataclass(frozen=True)
class PageAsset:
    id: str
    path: str
    sha256: str
    width_px: int
    height_px: int
    mime: str = "image/png"
