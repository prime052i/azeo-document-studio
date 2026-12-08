"""Exercise the same fixed adapter entry point used inside the frozen worker."""
from io import BytesIO
import json
from pathlib import Path
import runpy
from zipfile import ZipFile

from PIL import Image
import pytest

ROOT = Path(__file__).resolve().parents[1]
run_worker = runpy.run_path(str(ROOT / "apps/desktop/engine/worker.py"))["run"]


def test_desktop_adapter_roundtrip(tmp_path):
    with ZipFile(ROOT / "tests/fixtures/native-map-0.1.zip") as old:
        source = old.read("source.pdf")
    path = tmp_path / "source.pdf"
    path.write_bytes(source)
    output = tmp_path / "result"
    def run(operation, index=0):
        run_worker(["1", operation, str(path), str(output), str(index)])
        return output.read_bytes()

    assert run("inspect") == b"3"
    with Image.open(BytesIO(run("render", 1))) as page:
        assert page.format == "PNG"
    with ZipFile(BytesIO(run("export"))) as package:
        assert package.testzip() is None
        assert package.read("source.pdf") == source
        assert json.loads(package.read("document-model.json"))["pages"][0]["geometry"]["rotation"] == 90
    assert path.read_bytes() == source
    with pytest.raises(ValueError, match="Invalid page"):
        run("render", 3)


def test_desktop_adapter_protocol(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(b"%PDF")
    output = tmp_path / "result"
    for protocol, operation in [("2", "inspect"), ("1", "unknown")]:
        with pytest.raises(ValueError):
            run_worker([protocol, operation, str(source), str(output), "0"])
    assert not output.exists()
