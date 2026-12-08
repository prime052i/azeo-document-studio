"""Physical cells in ruled tables and conservative cross-page continuation evidence."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .document_model import Box, NativeDocument, NativePage, NativeTable

if TYPE_CHECKING:
    from pdfplumber.table import Table


@dataclass(frozen=True)
class GridCell:
    row: int
    column: int
    row_span: int
    column_span: int
    bounds: Box


@dataclass(frozen=True)
class Grid:
    xs: tuple[float, ...]
    ys: tuple[float, ...]
    cells: list[GridCell]


def reconstruct(table: Table, rows: list[list[str]], mapper: Callable[[Box], Box]) -> Grid | None:
    """Reject overlapping or incomplete grids. Raw extracted rows remain available."""
    mapped = [mapper(cell) for cell in table.cells]
    xs = sorted({v for cell in mapped for v in (cell[0], cell[2])})
    ys = sorted({v for cell in mapped for v in (cell[1], cell[3])})
    nr, nc = len(ys)-1, len(xs)-1
    if nr != len(rows) or nc <= 0 or any(len(row) != nc for row in rows):
        return None
    ix = {v:i for i,v in enumerate(xs)}
    iy = {v:i for i,v in enumerate(ys)}
    occupied = bytearray(nr * nc)
    cells = []
    for box in mapped:
        c, right, r, end = ix[box[0]], ix[box[2]], iy[box[1]], iy[box[3]]
        if r >= end or c >= right:
            return None
        for line in range(r, end):
            start, stop = line*nc+c, line*nc+right
            if occupied.find(1, start, stop) != -1:
                return None
            occupied[start:stop] = b"\x01" * (right-c)
        cells.append(GridCell(r, c, end-r, right-c, box))
    if not all(occupied):
        return None
    return Grid(tuple(xs), tuple(ys), sorted(cells, key=lambda cell: (cell.row, cell.column)))


@dataclass(frozen=True)
class Fragment:
    page: NativePage
    table: NativeTable
    repeated_header_rows: int = 0
    review: str | None = None


def _header(table: NativeTable) -> tuple[tuple[str, ...], ...]:
    if not table.grid:
        return ()
    cells = table.grid.cells
    banner = cells[0].column_span == len(table.grid.xs)-1 and cells[0].row_span == 1
    count = 2 if banner else 1
    if len(table.rows) <= count:
        return ()
    labels = table.rows[count-1]
    # Require multiple distinct textual labels; repeated numeric data alone is
    # insufficient evidence of a running header.
    if len({s for s in labels if any(ch.isalpha() for ch in s)}) < 2:
        return ()
    return tuple(tuple(row) for row in table.rows[:count])


def _continued(a: Fragment, b: Fragment) -> int:
    first, second = a.table, b.table
    if (a.page.number+1 != b.page.number or not first.grid or not second.grid
            or abs(a.page.geometry.width-b.page.geometry.width) > 2
            or first.bbox[3] < a.page.geometry.height*0.75 or second.bbox[1] > b.page.geometry.height*0.25):
        return 0
    if (len(first.grid.xs) != len(second.grid.xs) or
            any(abs(x-y)>2 for x,y in zip(first.grid.xs, second.grid.xs))):
        return 0
    header = _header(first)
    if not header or header != _header(second):
        return 0
    def header_spans(grid: Grid) -> list[tuple[int, ...]]:
        return [(c.row, c.column, c.row_span, c.column_span) for c in grid.cells if c.row < len(header)]
    return len(header) if header_spans(first.grid) == header_spans(second.grid) else 0


def groups(document: NativeDocument) -> Iterator[list[Fragment]]:
    current: list[Fragment] = []
    for page in document.pages:
        for table in sorted(page.tables, key=lambda t: (t.bbox[1], t.bbox[0])):
            fragment = Fragment(page, table)
            count = _continued(current[-1], fragment) if current else 0
            review = None
            if count:
                last_page = current[-1].page
                # Multiple tables at either seam make fragment identity ambiguous.
                if (sum(t.bbox[3] >= last_page.geometry.height*0.75 for t in last_page.tables) != 1 or
                        sum(t.bbox[1] <= page.geometry.height*0.25 for t in page.tables) != 1):
                    count = 0
                    review = "Several candidate tables near the page boundary. Review separately."
            elif (current and current[-1].page.number+1 == page.number and
                  current[-1].table.bbox[3] >= current[-1].page.geometry.height*0.75 and
                  table.bbox[1] <= page.geometry.height*0.25):
                review = "Adjacent fragments lack matching header and column evidence. Review separately."
            if current and not count:
                yield current
                current = []
            current.append(Fragment(page, table, count, review))
    if current:
        yield current


def record(document: NativeDocument) -> dict:
    result = []
    for fragments in groups(document):
        entries = []
        for fragment in fragments:
            table = fragment.table
            entry = {"source_table": table.id, "page": fragment.page.number, "bounds": table.bbox,
                     "repeated_header_rows": fragment.repeated_header_rows}
            if fragment.review:
                entry["review"] = fragment.review
            if table.grid:
                entry.update(x_edges=table.grid.xs, y_edges=table.grid.ys, cells=[
                    {"row": c.row, "column": c.column, "row_span": c.row_span, "column_span": c.column_span,
                     "bounds": c.bounds, "text": table.rows[c.row][c.column]} for c in table.grid.cells])
            else:
                entry.update(review="Irregular ruled geometry; inspect the original rows and page image",
                             rows=table.rows)
            entries.append(entry)
        result.append({"id": fragments[0].table.id, "fragments": entries})
    return {"schema_version": "1.0.0", "source_sha256": document.source_sha256,
            "coordinate_space": "rotated_crop_top_left_pt", "index_base": 0, "tables": result}
