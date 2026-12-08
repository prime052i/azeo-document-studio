"""Collect visible raster placements and captioned drawing groups in canonical page points."""
from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite
import re

from pdfplumber.page import Page

from .document_model import Box, NativeLine, NativeTable, PageGeometry

MAX_IMAGES = 64
MAX_PATHS = 512
MAX_CAPTIONS = 64
_CAPTION = re.compile(r"^\s*(?:fig(?:ure)?\.?|plate)\s+\d+[\w.()–-]*(?=[\s:.,)]|$)", re.I)


@dataclass(frozen=True)
class Figure:
    bbox: Box
    kind: str
    objects: tuple[str, ...]
    caption: str | None


def _union(a: Box, b: Box) -> Box:
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


def _near(a: Box, b: Box, gap: float) -> bool:
    return (a[0] <= b[2]+gap and b[0] <= a[2]+gap and a[1] <= b[3]+gap and b[1] <= a[3]+gap)


def _visible(box: Box, width: float, height: float) -> Box | None:
    x0, y0, x1, y1 = box
    clipped = max(0., x0), max(0., y0), min(width, x1), min(height, y1)
    return clipped if clipped[0] < clipped[2] and clipped[1] < clipped[3] else None


def _groups(objects: list[tuple[str, Box]]) -> list[tuple[tuple[str, ...], Box]]:
    # The page path limit bounds the all-pairs intersection test. Join actual primitive boxes,
    # rather than their expanding union, to keep separate plots inside the same envelope apart.
    parents = list(range(len(objects)))

    def root(i: int) -> int:
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for i, (_, box) in enumerate(objects):
        for j in range(i):
            if _near(box, objects[j][1], 4.0):
                parents[root(j)] = root(i)
    groups: dict[int, list[tuple[str, Box]]] = {}
    for i, obj in enumerate(objects):
        groups.setdefault(root(i), []).append(obj)
    result = []
    for members in groups.values():
        bounds = members[0][1]
        for _, box in members[1:]:
            bounds = _union(bounds, box)
        result.append((tuple(name for name, _ in members), bounds))
    return result


def collect(page: Page, geom: PageGeometry, lines: list[NativeLine], tables: list[NativeTable],
            transform: Callable[[Box], Box]) -> tuple[list[Figure], list[str]]:
    notes = []
    captions = [line for line in lines if _CAPTION.match(line.text)]
    if len(captions) > MAX_CAPTIONS:
        captions = captions[:MAX_CAPTIONS]
        notes.append("Caption search limit reached; other drawings remain in the page image")

    def bounds(obj: dict) -> Box:
        return transform((obj["x0"], obj["top"], obj["x1"], obj["bottom"]))

    rasters = []
    for i, image in enumerate(page.images[:MAX_IMAGES]):
        box = _visible(bounds(image), geom.width, geom.height)
        if box:
            rasters.append((f"image-{i+1}", box))
    if len(page.images) > MAX_IMAGES:
        notes.append("Raster placement limit reached; additional images remain in the page image")
    paths: list[tuple[str, Box]] = []
    if captions:
        shapes = [("line", page.lines), ("rect", page.rects), ("curve", page.curves)]
        if len(tables) > 128 or sum(len(items) for _, items in shapes) > MAX_PATHS:
            notes.append("Drawing path limit reached; vector content remains in the page image")
        else:
            for kind, items in shapes:
                for i, item in enumerate(items, 1):
                    x0, y0, x1, y1 = bounds(item)
                    if kind == "rect" and x1-x0 >= 0.95*geom.width and y1-y0 >= 0.95*geom.height:
                        continue
                    if any(t.bbox[0]-1 <= x0 <= x1 <= t.bbox[2]+1
                           and t.bbox[1]-1 <= y0 <= y1 <= t.bbox[3]+1 for t in tables):
                        continue
                    stroke = abs(float(item.get("linewidth") or 0.0)) * geom.user_unit / 2
                    if not isfinite(stroke):
                        raise ValueError("Invalid drawing stroke width")
                    pad = max(0.5, stroke)
                    box = _visible((x0-pad, y0-pad, x1+pad, y1+pad), geom.width, geom.height)
                    if box:
                        paths.append((f"{kind}-{i}", box))

    candidates = []
    # A full-page scan or background is already preserved by the page asset.
    backgrounds = [(name, box) for name, box in rasters if box == (0., 0., geom.width, geom.height)]
    foreground = [r for r in rasters if r not in backgrounds]
    groups = [((name,), box) for name, box in backgrounds] + _groups(foreground + paths)
    for objects, box in groups:
        images = any(name.startswith("image-") for name in objects)
        drawings = any(not name.startswith("image-") for name in objects)
        kind = "mixed" if images and drawings else "raster" if images else "vector"
        if kind != "vector" or min(box[2]-box[0], box[3]-box[1]) >= 8:
            candidates.append(Figure(box, kind, objects, None))

    matches: dict[int, str] = {}
    for caption in captions:
        ranked = []
        for index, region in enumerate(candidates):
            x0, y0, x1, y1 = region.bbox
            left, top, right, bottom = caption.bbox
            if index in matches or min(x1, right) <= max(x0, left):
                continue
            gap = top - y1 if top >= y1-1 else y0 - bottom
            if -1 <= gap <= 36:
                ranked.append((max(0., gap), abs(x0-left), index))
        ranked.sort()
        if ranked and (len(ranked) == 1 or ranked[0][:2] != ranked[1][:2]):
            matches[ranked[0][2]] = caption.id
        else:
            notes.append(f"Caption {caption.id} has no unambiguous nearby figure")
    figures = [Figure(r.bbox, r.kind, r.objects, matches.get(i)) for i, r in enumerate(candidates)
               if r.kind != "vector" or i in matches]
    return sorted(figures, key=lambda r: (r.bbox[1], r.bbox[0])), notes
