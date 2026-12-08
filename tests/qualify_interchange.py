"""Re-save synthetic Office fixtures in LibreOffice and validate published EPUBs."""
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from lxml import etree

from azeo_document_studio.markdown_publish import publish_markdown
from azeo_document_studio.office_import import import_office
from interchange_samples import office_fixture


def check(soffice: Path, java: Path, epubcheck: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        reopened = work / "resaved"
        reopened.mkdir()
        for extension, expected in (("docx", "12 kPa"), ("xlsx", "0014"), ("pptx", "Notes B")):
            original = work / ("source." + extension)
            original.write_bytes(office_fixture(extension))
            subprocess.run([str(soffice), "--headless", "-env:UserInstallation="+(work/"profile").as_uri(),
                            "--convert-to", extension, "--outdir", str(reopened), str(original)], check=True, timeout=120)
            draft = import_office((reopened/original.name).read_bytes(), extension)
            book = work/(extension + ".epub")
            book.write_bytes(publish_markdown(draft.text, "epub"))
            with ZipFile(book) as archive:
                visible = "".join(etree.fromstring(archive.read("EPUB/document.xhtml")).itertext())
            assert expected in visible
            if extension == "xlsx":
                assert "=1+2" in visible and "Cached value: 3" in visible
            subprocess.run([str(java), "-jar", str(epubcheck), "--failonwarnings", str(book)], check=True, timeout=120)


if __name__ == "__main__":
    check(*(Path(arg).resolve() for arg in sys.argv[1:]))
