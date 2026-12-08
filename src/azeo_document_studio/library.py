"""Explicit local PDF text library, backed by SQLite FTS5."""
from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import sqlite3
from typing import Iterator

import pypdfium2 as pdfium

from .native_pdf import MAX_BYTES, MAX_GLYPHS, inspect
from .pdf_renderer import _PDFIUM_LOCK
from .pdf_viewer import MAX_PAGE_GLYPHS

APPLICATION_ID = 0x415A4C42
MAX_DOCUMENTS = 1000


def initialize(folder: Path) -> None:
    """Create a new private library directory. Refuse an existing directory."""
    folder.mkdir(mode=0o700)
    with closing(sqlite3.connect(folder / "library.sqlite3")) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("BEGIN IMMEDIATE")
        with db:
            db.execute(f"PRAGMA application_id={APPLICATION_ID}")
            db.execute("PRAGMA user_version=1")
            db.execute("CREATE TABLE documents (digest TEXT PRIMARY KEY, name TEXT NOT NULL, pages INTEGER NOT NULL)")
            db.execute("CREATE VIRTUAL TABLE page_text USING fts5(digest UNINDEXED, page UNINDEXED, body, tokenize='unicode61')")


@contextmanager
def library(folder: Path) -> Iterator[sqlite3.Connection]:
    file = (folder / "library.sqlite3").resolve(strict=True)
    with closing(sqlite3.connect(file.as_uri() + "?mode=rw", uri=True, timeout=10)) as db:
        if (db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID
                or db.execute("PRAGMA user_version").fetchone()[0] != 1):
            raise ValueError("Unrecognized library format")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("PRAGMA max_page_count=65536")
        db.row_factory = sqlite3.Row
        yield db


def _text_pages(data: bytes) -> list[str]:
    inspect(data)
    result = []
    remaining = MAX_GLYPHS
    with _PDFIUM_LOCK, closing(pdfium.PdfDocument(data)) as doc:
        for i in range(len(doc)):
            with closing(doc[i]) as page, closing(page.get_textpage()) as text:
                count = text.count_chars()
                if not 0 <= count <= min(remaining, MAX_PAGE_GLYPHS):
                    raise ValueError("Document exceeds the library text limit")
                remaining -= count
                result.append(text.get_text_bounded())
    return result


def add(db: sqlite3.Connection, path: Path) -> dict[str, object]:
    if not path.is_file():
        raise ValueError("Select a regular PDF file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Document exceeds the 50 MiB input limit")
    digest = sha256(data).hexdigest()
    params = (digest,)
    if db.execute("SELECT 1 FROM documents WHERE digest=?", params).fetchone():
        return {"id": digest, "status": "already indexed"}
    pages = _text_pages(data)
    db.execute("BEGIN IMMEDIATE")
    with db:
        if db.execute("SELECT 1 FROM documents WHERE digest=?", params).fetchone():
            return {"id": digest, "status": "already indexed"}
        if db.execute("SELECT count(*) FROM documents").fetchone()[0] >= MAX_DOCUMENTS:
            raise ValueError("Library document limit reached")
        db.execute("INSERT INTO documents VALUES(?,?,?)", (digest, path.name, len(pages)))
        db.executemany("INSERT INTO page_text VALUES(?,?,?)",
                       ((digest, number, body) for number, body in enumerate(pages, start=1)))
    return {"id": digest, "status": "indexed", "pages": len(pages)}


def search(db: sqlite3.Connection, query: str) -> list[dict]:
    words = query.split()
    if not 1 <= len(words) <= 16 or len(query) > 256:
        raise ValueError("Enter one to sixteen search terms, up to 256 characters")
    # Quote each term so document searches cannot introduce FTS operators.
    expression = " AND ".join('"' + word.replace('"', '""') + '"' for word in words)
    rows = db.execute("""
        SELECT documents.digest AS id, name, page, snippet(page_text, 2, '', '', '…', 18) AS excerpt
          FROM page_text JOIN documents ON documents.digest = page_text.digest
         WHERE page_text MATCH ? ORDER BY rank, documents.digest, page LIMIT 100
        """, (expression,))
    return [dict(row) for row in rows]


def forget(db: sqlite3.Connection, digest: str) -> None:
    db.execute("BEGIN IMMEDIATE")
    with db:
        if db.execute("DELETE FROM documents WHERE digest=?", (digest,)).rowcount != 1:
            raise ValueError("Unknown library document")
        db.execute("DELETE FROM page_text WHERE digest=?", (digest,))


def main(argv: list[str] | None = None) -> int:
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(description="Search native PDF text in an explicitly selected local library")
    parser.add_argument("library", type=Path, help="private library directory")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("init", help="create a new directory containing a plaintext search index")
    actions.add_parser("list", help="show indexed document IDs, filenames and page counts")
    actions.add_parser("add", help="index selected PDFs, one transaction per file").add_argument("files", nargs="+", type=Path)
    actions.add_parser("search").add_argument("query")
    actions.add_parser("forget").add_argument("id")
    args = parser.parse_args(argv)
    try:
        if args.action == "init":
            initialize(args.library)
            return 0
        with library(args.library) as db:
            if args.action == "add":
                if len(args.files) > 32:
                    raise ValueError("Select at most 32 files per batch")
                failed = False
                for path in args.files:
                    try:
                        result = add(db, path)
                    except (OSError, ValueError, sqlite3.DatabaseError, pdfium.PdfiumError) as exc:
                        result = {"status": "failed", "reason": str(exc)}
                        failed = True
                    print(json.dumps({"name": path.name, **result}), flush=True)
                return int(failed)
            if args.action == "forget":
                forget(db, args.id)
            else:
                rows = search(db, args.query) if args.action == "search" else [
                    dict(row) for row in db.execute("SELECT digest AS id, name, pages FROM documents ORDER BY name,digest")]
                print(json.dumps(rows, ensure_ascii=False))
        return 0
    except (OSError, ValueError, sqlite3.DatabaseError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
