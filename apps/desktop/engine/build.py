"""Build the platform-local PDF adapter for Tauri externalBin."""
import argparse
from importlib.resources import files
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
    options.add_argument("--ocr-models", type=Path, help="include verified local OCR models and their license")
    options.add_argument("--signing", action="store_true", help="include the pinned local PDF signing extra")
    args = options.parse_args()
    modules = ["--exclude-module", "docling_parse", "--exclude-module", "docling_core"]
    if args.layout:
        from azeo_document_studio.docling_layout import available
        if not available():
            options.error("install the project's layout extra before building a layout-enabled worker")
        modules = ["--copy-metadata", "docling-parse", "--copy-metadata", "docling-core",
                   "--collect-data", "docling_parse", "--collect-data", "docling_core"]
    if args.signing:
        from azeo_document_studio.pdf_signatures import available as signing_available
        if not signing_available():
            options.error("install the signing extra before building a signing-enabled worker")
        modules.extend(["--copy-metadata", "pyHanko", "--collect-data", "pyhanko"])
    else:
        modules.extend(["--exclude-module", "pyhanko", "--exclude-module", "pyhanko_certvalidator"])
    if args.ocr_models:
        from importlib.util import find_spec
        from azeo_document_studio.ocr_models import DIGESTS, LICENSE_DIGEST, verified
        if find_spec("tesserocr") is None:
            options.error("install the OCR extra before building an OCR-enabled worker")
        models = args.ocr_models.resolve()
        for name, digest in {**{k+".traineddata": v for k, v in DIGESTS.items()},
                             "LICENSE": LICENSE_DIGEST}.items():
            if not verified(models / name, digest):
                options.error(f"missing or incorrect OCR model distribution file: {name}")
            modules.extend(["--add-data", f"{models / name}:azeo_document_studio/tessdata"])
        modules.extend(["--collect-all", "tesserocr", "--copy-metadata", "tesserocr"])
    else:
        modules.extend(["--exclude-module", "tesserocr"])
    host = subprocess.check_output(["rustc", "-vV"], text=True)
    triple = next(line.removeprefix("host: ") for line in host.splitlines() if line.startswith("host: "))
    extension = ".exe" if os.name == "nt" else ""
    binaries = ROOT / "src-tauri" / "binaries"
    binaries.mkdir(exist_ok=True)
    if sys.platform == "darwin":
        spool_helper = binaries / ("azeo-print-capture-" + triple)
        subprocess.run(["xcrun", "clang", "-Wall", "-Wextra", "-Werror", "-O2",
                        str(ROOT / "macos/printer/capture.c"), "-lcups", "-o", str(spool_helper)], check=True)
    with tempfile.TemporaryDirectory(prefix="azeo-engine-build-") as tmp:
        subprocess.run([
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--name", "azeo-engine",
            "--specpath", tmp, "--distpath", tmp, "--workpath", str(Path(tmp) / "work"),
            "--paths", str(ROOT.parents[1] / "src"),
            "--add-data", f"{files('reportlab').joinpath('fonts', 'Vera.ttf')}:reportlab/fonts",
            "--add-data", f"{files('reportlab').joinpath('fonts', 'VeraBd.ttf')}:reportlab/fonts",
            "--add-data", f"{files('reportlab').joinpath('fonts', 'bitstream-vera-license.txt')}:reportlab/fonts",
            "--collect-data", "docx", "--collect-data", "pptx",
            # python-pptx opens notes via oxml/../templates. Its Python-only
            # oxml directory must exist on disk in the extracted worker.
            "--add-data", f"{files('pptx.oxml').joinpath('__init__.py')}:pptx/oxml",
            "--collect-data", "pdfminer", "--collect-all", "pypdfium2_raw",
            "--copy-metadata", "pdfplumber", "--copy-metadata", "pypdfium2",
            "--copy-metadata", "pdfminer.six", *modules, str(ROOT / "engine" / "worker.py"),
        ], check=True, cwd=tmp)
        shutil.copy2(Path(tmp) / ("azeo-engine" + extension), binaries / ("azeo-engine-" + triple + extension))


if __name__ == "__main__":
    main()
