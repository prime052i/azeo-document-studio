"""Conservative reading order for horizontal native text in a separate review projection."""
from __future__ import annotations

from bisect import bisect_left
from collections import Counter
from dataclasses import dataclass
from io import StringIO
from statistics import median
from typing import Literal

from .document_model import Box, NativePage

Projection = Literal["single_column", "two_columns", "source_order", "page_image"]


@dataclass(frozen=True)
class Run:
    text: str
    bbox: Box
    # Native word-cell indices, or the original line ID for a source-order fallback.
    source_ids: tuple[str, ...]


@dataclass(frozen=True)
class PageOrder:
    method: Projection
    runs: list[Run]
    review: str | None = None


def source_order(page: NativePage, reason: str) -> PageOrder:
    lines = [Run(line.text, line.bbox, (line.id,)) for line in page.lines]
    return PageOrder("source_order" if lines else "page_image", lines, reason)


def _characters(text: str) -> Counter[str]:
    return Counter(char for char in text if not char.isspace())


def _combine(words: list[Run]) -> Run:
    boxes = [word.bbox for word in words]
    return Run(" ".join(word.text for word in words),
               (min(b[0] for b in boxes), min(b[1] for b in boxes),
                max(b[2] for b in boxes), max(b[3] for b in boxes)),
               tuple(i for word in words for i in word.source_ids))


def _row_runs(words: list[Run], page_width: float) -> list[Run]:
    words.sort(key=lambda word: word.bbox[0])
    parts: list[Run] = []
    start = 0
    for index in range(1, len(words)):
        left, right = words[index-1].bbox, words[index].bbox
        height = max(left[3]-left[1], right[3]-right[1])
        if right[0]-left[2] > max(2 * height, 0.045 * page_width):
            parts.append(_combine(words[start:index]))
            start = index
    parts.append(_combine(words[start:]))
    return parts


def _rows(words: list[Run]) -> list[list[Run]]:
    def center(word: Run) -> float:
        return (word.bbox[1] + word.bbox[3]) / 2

    rows: list[list[Run]] = []
    row: list[Run] = []
    for word in sorted(words, key=lambda w: (center(w), w.bbox[0])):
        if row:
            first = row[0]
            height = min(word.bbox[3]-word.bbox[1], first.bbox[3]-first.bbox[1])
            if center(word) - center(first) > 0.4 * height:
                rows.append(row)
                row = []
        row.append(word)
    if row:
        rows.append(row)
    return rows


def _divider(words: list[Run], left: float, right: float) -> float:
    # Ragged line ends can extend into the gap inferred from paired rows.
    # Within that interval choose the widest strip crossed by the fewest words.
    events: Counter[float] = Counter({left: 0, right: 0})
    for word in words:
        start, end = max(left, word.bbox[0]), min(right, word.bbox[2])
        if start < end:
            events[start] += 1
            events[end] -= 1
    positions = sorted(events)
    crossings = 0
    strips = []
    for start, end in zip(positions, positions[1:]):
        crossings += events[start]
        strips.append((crossings, start - end, (start + end) / 2))
    return min(strips)[2]


def order_words(page: NativePage, words: list[Run]) -> PageOrder:
    if not words or page.tables:
        return source_order(page, "No native words" if not words else "Detected table requires review")
    if _characters(page.text) != _characters("".join(word.text for word in words)):
        return source_order(page, "Native parsers disagree on character coverage")

    width = page.geometry.width
    raw_rows = _rows(words)
    rows = [_row_runs(row, width) for row in raw_rows]
    if any(len(parts) > 2 for parts in rows):
        return source_order(page, "More than two aligned text regions")
    paired = [r for r in rows if len(r) == 2]
    if not paired:
        # Staggered columns can lack a shared baseline. Avoid calling them one column.
        midpoint = width / 2
        left = [r[0].bbox for r in rows if r[0].bbox[2] < midpoint]
        right = [r[0].bbox for r in rows if r[0].bbox[0] > midpoint]
        if left and right and max(min(b[1] for b in left), min(b[1] for b in right)) < min(
                max(b[3] for b in left), max(b[3] for b in right)):
            return source_order(page, "Staggered text regions require review")
        return PageOrder("single_column", [r[0] for r in rows])
    gutter_left = max(r[0].bbox[2] for r in paired)
    gutter_right = min(r[1].bbox[0] for r in paired)
    typical_height = median(word.bbox[3] - word.bbox[1] for word in words)
    minimum_gutter = 0.045 * width if len(paired) == 2 else max(4.0, 0.45 * typical_height)
    if len(paired) < 2 or gutter_right - gutter_left < minimum_gutter:
        return source_order(page, "Insufficient evidence for a consistent column gap")
    # A spanning line ends a band. Read each band down the left, then down the right.
    gutter = _divider(words, gutter_left, gutter_right)
    right_anchors = sorted({r[1].bbox[0] for r in paired})
    result: list[Run] = []
    left_column: list[Run] = []
    right_column: list[Run] = []
    def flush_columns() -> None:
        for column in (left_column, right_column):
            for line in _rows(column):
                result.append(_combine(sorted(line, key=lambda w: w.bbox[0])))
            column.clear()

    for row in raw_rows:
        left_words = [w for w in row if w.bbox[2] <= gutter]
        right_words = [w for w in row if w.bbox[0] >= gutter]
        crossing = len(left_words) + len(right_words) != len(row)
        # A short ordinary word space at the divider can belong to a spanning title.
        if left_words and right_words:
            right_start = min(w.bbox[0] for w in right_words)
            gap = right_start - max(w.bbox[2] for w in left_words)
            index = bisect_left(right_anchors, right_start - 1.0)
            aligned = index < len(right_anchors) and right_anchors[index] <= right_start + 1.0
            crossing |= gap < 0.45 * typical_height and not aligned
        if crossing:
            flush_columns()
            result.append(_combine(sorted(row, key=lambda w: w.bbox[0])))
        else:
            left_column.extend(left_words)
            right_column.extend(right_words)
    flush_columns()
    return PageOrder("two_columns", result)


def render_projection(pages: list[PageOrder]) -> tuple[str, list[dict]]:
    text = StringIO()
    records = []
    for number, page in enumerate(pages, 1):
        text.write(f"## Page {number}\n\n")
        blocks = []
        for index, run in enumerate(page.runs, 1):
            start = text.tell()
            text.write(run.text)
            blocks.append({"id": f"p{number}-layout{index}", "bbox": run.bbox,
                           "source_ids": run.source_ids, "markdown_range": [start, text.tell()]})
            text.write("\n")
        record = {"page": number, "method": page.method, "review": page.review, "blocks": blocks}
        if not blocks:
            start = text.tell()
            text.write(f"![Source page {number}](assets/page_{number:04d}.png)")
            record["page_image"] = {"source_id": f"p{number}-image", "markdown_range": [start, text.tell()]}
            text.write("\n")
        text.write("\n")
        records.append(record)
    return text.getvalue(), records
