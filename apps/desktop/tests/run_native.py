"""Run the opt-in smoke executable on a machine with a desktop session."""
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

DESKTOP = Path(__file__).resolve().parents[1]
REPO = DESKTOP.parents[1]


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="azeo-native-smoke-") as folder:
        work = Path(folder)
        pdf = work / "Calibration.pdf"
        notes = work / "Review.md"
        notes.write_text("# Review\n\nCheck the native table on page two.\n", encoding="utf-8")
        with ZipFile(REPO / "tests" / "fixtures" / "native-map-0.1.zip") as archive:
            reader = PdfReader(BytesIO(archive.read("source.pdf")))
            writer = PdfWriter()
            writer.append_pages_from_reader(reader)
            writer.add_outline_item("Measurements", 1)
            writer.write(pdf)
        benchmark = "--benchmark" in sys.argv[2:]
        if benchmark:
            pdf = work / "100 pages.pdf"
            canvas = Canvas(str(pdf), pagesize=(612, 792), invariant=True)
            for i in range(100):
                canvas.drawString(72, 720, f"Navigation benchmark page {i+1}")
                canvas.showPage()
            canvas.save()
        binary = Path(sys.argv[1]).resolve()
        result = subprocess.run([str(binary), str(notes), str(pdf)], cwd=work,
                                env={**os.environ, "AZEO_SMOKE_FOLDER": folder},
                                capture_output=True, text=True, timeout=160)
        # GUI subsystem builds on Windows may have no attached stdout. This marker
        # is written only by the test build after the webview assertions resolve.
        report = work / "result.json"
        if not report.exists():
            raise RuntimeError(f"Native smoke did not finish ({result.returncode}). {result.stderr[-1500:]}")
        status = json.loads(report.read_text(encoding="utf-8"))
        print(status)
        if result.returncode or not status["passed"]:
            print(result.stderr[-800:], file=sys.stderr)
            raise SystemExit(1)
        if benchmark:
            return
        with ZipFile(work / "Calibration.zip") as exported:
            assert exported.testzip() is None
            assert exported.read("source.pdf") == pdf.read_bytes()
            model = json.loads(exported.read("document-model.json"))
            assert len(model["pages"]) == 3 and model["schema_version"] == "1.0.0"


if __name__ == "__main__":
    main()
