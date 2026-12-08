import json
import sqlite3

import pytest

from azeo_document_studio.library import add, forget, initialize, library, main, search
from compare_samples import pages


def test_index_lifecycle_and_revisions(tmp_path):
    folder, file = tmp_path / "library", tmp_path / "Sample.pdf"
    initialize(folder)
    with pytest.raises(FileExistsError):
        initialize(folder)
    file.write_bytes(pages(("Température stable", False), ("Winter field notes", False)))
    with library(folder) as db:
        original = add(db, file)
        assert add(db, file)["status"] == "already indexed"
        assert [r["page"] for r in search(db, "hiver")] == []
        assert [r["page"] for r in search(db, "temperature")] == [1]
        assert search(db, "winter notes")[0]["excerpt"] == "Winter field notes"
        assert search(db, "winter OR temperature") == []
        file.write_bytes(pages(("Winter revised", False)))
        revised = add(db, file)
        assert len(search(db, "winter")) == 2 and revised["id"] != original["id"]
        forget(db, original["id"])
    with library(folder) as db:
        assert [r["id"] for r in search(db, "winter")] == [revised["id"]]
    assert file.read_bytes() == pages(("Winter revised", False))


def test_failed_transaction_and_retry(tmp_path, capsys):
    folder, source, other = tmp_path / "library", tmp_path / "One.pdf", tmp_path / "Two.pdf"
    assert main([str(folder), "init"]) == 0
    source.write_bytes(pages(("Sample", False)))
    other.write_bytes(b"unreadable")
    args = [str(folder), "add", str(source), str(other)]
    assert main(args) == 1
    assert [json.loads(line)["status"] for line in capsys.readouterr().out.splitlines()] == ["indexed", "failed"]
    other.write_bytes(pages(("Fixed", False)))
    assert main(args) == 0
    assert [json.loads(line)["status"] for line in capsys.readouterr().out.splitlines()] == ["already indexed", "indexed"]
    with library(folder) as db:
        # Inject a write failure after inserting document metadata.
        def reject(action, table, *_):
            return sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_INSERT and table == "page_text" else sqlite3.SQLITE_OK
        db.set_authorizer(reject)
        other.write_bytes(pages(("Transient", False)))
        with pytest.raises(sqlite3.DatabaseError):
            add(db, other)
        db.set_authorizer(None)
        assert db.execute("SELECT count(*) FROM documents").fetchone()[0] == 2
        assert add(db, other)["status"] == "indexed"
