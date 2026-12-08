"""Build the platform-local PDF adapter for Tauri externalBin."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--layout", action="store_true", help="include the pinned, locally installed Docling layout extra")
    layout = options.parse_args().layout
    modules = ["--exclude-module", "docling_parse", "--exclude-module", "docling_core"]
    if layout:
        from azeo_document_studio.docling_layout import available
        if not available():
            options.error("install the project's layout extra before building a layout-enabled worker")
        modules = ["--copy-metadata", "docling-parse", "--copy-metadata", "docling-core",
                   "--collect-data", "docling_parse", "--collect-data", "docling_core"]
    host = subprocess.check_output(["rustc", "-vV"], text=True)
    triple = next(line.removeprefix("host: ") for line in host.splitlines() if line.startswith("host: "))
    extension = ".exe" if os.name == "nt" else ""
    binaries = ROOT / "src-tauri" / "binaries"
    binaries.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="azeo-engine-build-") as tmp:
        subprocess.run([
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--name", "azeo-engine",
            "--specpath", tmp, "--distpath", tmp, "--workpath", str(Path(tmp) / "work"),
            "--paths", str(ROOT.parents[1] / "src"),
            "--collect-data", "pdfminer", "--collect-all", "pypdfium2_raw",
            "--copy-metadata", "pdfplumber", "--copy-metadata", "pypdfium2",
            "--copy-metadata", "pdfminer.six", *modules, str(ROOT / "engine" / "worker.py"),
        ], check=True, cwd=tmp)
        shutil.copy2(Path(tmp) / ("azeo-engine" + extension), binaries / ("azeo-engine-" + triple + extension))


if __name__ == "__main__":
    main()
