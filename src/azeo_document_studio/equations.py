"""Recognize a bounded subset of displayed, horizontal native PDF equations."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import re

from pdfplumber.page import Page

from .document_model import Box, NativeLine, NativeTable, PageGeometry

COMMANDS = {"α":"alpha", "β":"beta", "γ":"gamma", "δ":"delta", "θ":"theta", "λ":"lambda",
            "μ":"mu", "π":"pi", "ρ":"rho", "σ":"sigma", "ω":"omega", "Δ":"Delta", "Ω":"Omega",
            "×":"times", "·":"cdot", "±":"pm", "≤":"leq", "≥":"geq", "≠":"ne"}
ALPHABET = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-−=/().,<>") | COMMANDS.keys()
MAX_REGIONS = 32
CAPTION = re.compile(r"^(?:Eq\.|Equation)\s+\d+[a-z]?\b", re.I)


def tex(text: str) -> str:
    return "".join("\\"+COMMANDS[c]+" " if c in COMMANDS else "-" if c == "−" else c for c in text)


@dataclass(frozen=True)
class Term:
    text: str
    sub: str = ""
    sup: str = ""

    def latex(self) -> str:
        return tex(self.text) + ("_{"+tex(self.sub)+"}" if self.sub else "") + ("^{"+tex(self.sup)+"}" if self.sup else "")


@dataclass(frozen=True)
class Fraction:
    numerator: str
    denominator: str

    def latex(self) -> str:
        return r"\frac{" + tex(self.numerator) + "}{" + tex(self.denominator) + "}"


@dataclass(frozen=True)
class Equation:
    bounds: Box
    items: tuple[Term | Fraction, ...]
    review: str
    caption: str | None = None

    def latex(self) -> str | None:
        return "".join(item.latex() for item in self.items).strip() if self.items else None


@dataclass(frozen=True)
class Glyph:
    text: str
    box: Box
    horizontal: bool

    @property
    def height(self) -> float:
        return self.box[3]-self.box[1]


def _bounds(boxes: list[Box]) -> Box:
    return min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)


def _intersection(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _region(anchor: Glyph, glyphs: list[Glyph], bars: list[Box]) -> tuple[list[Glyph], list[Box]]:
    # Connect horizontal extents across small typographic gaps around this '='.
    mid = (anchor.box[1]+anchor.box[3])/2
    em = anchor.height
    intervals = [(g.box,g) for g in glyphs if abs((g.box[1]+g.box[3])/2-mid) <= 1.4*em]
    intervals.extend((b,None) for b in bars if abs(b[1]-mid) <= 0.5*em)
    group = []
    right = float("-inf")
    for box, glyph in sorted(intervals, key=lambda entry:entry[0][0]):
        if box[0] > right+1.3*em:
            if any(g is anchor for _,g in group):
                break
            group = []
            right = box[2]
        group.append((box,glyph))
        right = max(right, box[2])
    return [g for _,g in group if g is not None], [b for b,g in group if g is None]


def _plain(glyphs: list[Glyph], anchor: Glyph) -> list[tuple[float, Term]]:
    base = []
    scripts = []
    em = anchor.height
    for glyph in sorted(glyphs, key=lambda g:g.box[0]):
        offset = (glyph.box[3]-anchor.box[3])/em
        if 0.75 <= glyph.height/em <= 1.3 and abs(offset) <= 0.25:
            base.append(glyph)
        elif 0.35 <= glyph.height/em <= 0.88 and 0.14 < abs(offset) <= 1:
            scripts.append((glyph, "sup" if offset < 0 else "sub"))
        else:
            raise ValueError("Unresolved vertical glyph arrangement")
    attachments = [dict(sub="",sup="") for _ in base]
    for glyph, kind in scripts:
        index = next((i for i in reversed(range(len(base))) if base[i].box[2] <= glyph.box[0]+0.12*em), -1)
        if (index < 0 or not base[index].text.isalnum() or glyph.box[0]-base[index].box[2] > 1.8*em
                or not all(c.isalnum() or c in "+-−" for c in glyph.text)):
            raise ValueError("Unresolved script attachment")
        attachments[index][kind] += glyph.text
    return [(g.box[0], Term(g.text, **scripts)) for g,scripts in zip(base, attachments)]


def _tokens(glyphs: list[Glyph], bars: list[Box], anchor: Glyph) -> tuple[Term | Fraction, ...]:
    if len(glyphs) > 256 or any(not g.horizontal or len(g.text) != 1 or g.text not in ALPHABET for g in glyphs):
        raise ValueError("Unsupported symbol or writing direction")
    if len(bars) > 1:
        raise ValueError("Multiple or nested fraction bars require review")
    fractions = []
    if bars:
        bar = bars[0]
        inside = [g for g in glyphs if bar[0] <= (g.box[0]+g.box[2])/2 <= bar[2]]
        if anchor in inside or not inside:
            raise ValueError("Unresolved horizontal rule")
        parts = []
        for above in (True, False):
            part = sorted((g for g in inside if ((g.box[1]+g.box[3])/2 < bar[1]) == above), key=lambda g:g.box[0])
            if (not part or max(g.box[3] for g in part)-min(g.box[3] for g in part) > .22*anchor.height
                    or any(not (g.text.isalnum() or g.text in ".+-−") for g in part)):
                raise ValueError("Unresolved fraction operands")
            parts.append("".join(g.text for g in part))
        fractions.append((bar[0], Fraction(*parts)))
        glyphs = [g for g in glyphs if g not in inside]
    items = tuple(item for _,item in sorted([*_plain(glyphs, anchor), *fractions], key=lambda pair:pair[0]))
    flat = "".join(i.text if isinstance(i,Term) else "1" for i in items)
    if flat.count("=") != 1 or flat.startswith("=") or flat.endswith("=") or re.search("[A-Za-z]{4,}", flat):
        raise ValueError("Text does not resolve to a supported standalone equality")
    depth = 0
    for ch in flat:
        depth += (ch == "(") - (ch == ")")
        if depth < 0:
            break
    if depth:
        raise ValueError("Unbalanced formula delimiters")
    return items


def collect(page: Page, geometry: PageGeometry, mapper: Callable[[Box], Box], lines: list[NativeLine],
            tables: list[NativeTable]) -> tuple[list[Equation], list[str]]:
    if (geometry.rotation or len(page.chars)>12_000 or len(page.lines)+len(page.rects)+len(page.curves)>1000
            or len(page.images)>64 or len(tables)>128):
        return [], ["Formula analysis skipped for page rotation or complexity. Review the original page."]
    def box(obj: dict) -> Box:
        return mapper((obj["x0"],obj["top"],obj["x1"],obj["bottom"]))
    glyphs = []
    for ch in page.chars:
        if not ch["text"].strip():
            continue
        a,b,c,d = ch["matrix"][:4]
        bounds = box(ch)
        # Standard symbolic fonts without usable Unicode maps can emerge as
        # Latin letters or zero-width glyphs from the native parser.
        symbolic = ch["fontname"].split("+")[-1] in {"Symbol", "ZapfDingbats"}
        reliable = a>0 and d>0 and abs(b)+abs(c)<1e-5 and bounds[2]>bounds[0] and not symbolic
        glyphs.append(Glyph(ch["text"], bounds, reliable))
    anchors = [g for g in glyphs if g.text == "=" and g.height>0 and not any(_intersection(g.box,t.bbox) for t in tables)]
    boxes = [(box(obj), kind) for kind, objects in (("line",page.lines), ("rect",page.rects), ("curve",page.curves))
             for obj in objects]
    bars = [b for b,kind in boxes if kind != "curve" and b[3]-b[1] <= 1.5 and b[2]-b[0] >= 3]
    images = [box(obj) for obj in page.images]
    warnings = []
    results = []
    used = set()
    viewport = (0,0,geometry.width,geometry.height)
    for anchor in anchors:
        if anchor in used or not _intersection(anchor.box, viewport):
            continue
        if len(results) >= MAX_REGIONS:
            warnings.append("Formula region limit reached. Review the remaining page content.")
            break
        region, rules = _region(anchor, glyphs, bars)
        used.update(g for g in region if g.text=="=")
        bounds = _bounds([g.box for g in region]+rules)
        clipped = bounds[0] < 0 or bounds[1] < 0 or bounds[2] > geometry.width or bounds[3] > geometry.height
        # Retain a little ink margin for strokes and glyph overhang.
        bounds = (max(0.,bounds[0]-2),max(0.,bounds[1]-2),min(geometry.width,bounds[2]+2),min(geometry.height,bounds[3]+2))
        try:
            if clipped:
                raise ValueError("Formula extends beyond the displayed crop")
            if (any(_intersection(bounds,b) for b in images) or
                    any(_intersection(bounds,b) for b,kind in boxes if b not in rules)):
                raise ValueError("Overlapping graphics require visual review")
            items = _tokens(region, rules, anchor)
            review = "Native glyph candidate. Compare with the source crop."
        except ValueError as error:
            items, review = (), str(error)
        results.append(Equation(bounds, items, review))
    for line in lines:
        if not CAPTION.match(line.text):
            continue
        if len(results) >= MAX_REGIONS:
            warnings.append("Equation caption limit reached. Review the original page.")
            break
        nearby = [b for b in images if 0 <= line.bbox[1]-b[3] <= 28 and b[0] < line.bbox[2] and line.bbox[0] < b[2]]
        if len(nearby)==1 and _intersection(nearby[0],viewport):
            b = nearby[0]
            results.append(Equation((max(0.,b[0]),max(0.,b[1]),min(b[2],geometry.width),min(b[3],geometry.height)),
                                    (), "Raster equation. Transcription requires review.", line.id))
    return results, warnings
