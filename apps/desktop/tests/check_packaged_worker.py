"""Verify the PDF engine in an unpacked native app using a synthetic legacy ZIP."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile


def check(executable: Path) -> None:
    fixture = Path(__file__).resolve().parents[3] / "tests/fixtures/native-map-0.1.zip"
    with ZipFile(fixture) as old, tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "fixture.pdf"
        pdf.write_bytes(old.read("source.pdf"))
        result = Path(tmp) / "result"
        for operation in ("inspect", "render", "export"):
            subprocess.run([str(executable), "1", operation, str(pdf), str(result), "0"],
                           check=True, timeout=120, cwd=tmp)
            if operation == "inspect":
                assert result.read_bytes() == b"3"
            elif operation == "render":
                assert result.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        with ZipFile(result) as exported:
            assert exported.testzip() is None
            assert exported.read("source.pdf") == old.read("source.pdf")
            model = json.loads(exported.read("document-model.json"))
            assert len(model["pages"]) == 3 and model["schema_version"] == "1.0.0"
    print("Packaged worker passed inspection, rendering and mapped ZIP export")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
