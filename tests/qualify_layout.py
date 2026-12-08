"""Compare local W3C PDF3 example PDFs with text order in their authoring documents."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from defusedxml import ElementTree
from azeo_document_studio.docling_layout import project
from azeo_document_studio.native_pdf import extract_document

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
ODF = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"


STYLE = "{urn:oasis:names:tc:opendocument:xmlns:style:1.0}"


def xml_member(archive: ZipFile, name: str):
    member = archive.getinfo(name)
    if member.file_size > 4 * 1024 * 1024:
        raise ValueError("Authoring example exceeds the comparison limit")
    return ElementTree.fromstring(archive.read(member))


def word_paragraphs(archive: ZipFile) -> list[str]:
    doc = xml_member(archive, "word/document.xml")
    numbering = xml_member(archive, "word/numbering.xml")
    abstract = {e.get(WORD+"abstractNumId"): e.find(WORD+"lvl") for e in numbering.iter(WORD+"abstractNum")}
    styles = {e.get(WORD+"numId"): abstract[e.find(WORD+"abstractNumId").get(WORD+"val")]
              for e in numbering.iter(WORD+"num")}
    counts: Counter[str] = Counter()
    paragraphs = []
    for p in doc.iter(WORD+"p"):
        prefix = ""
        num_id = p.find(f"{WORD}pPr/{WORD}numPr/{WORD}numId")
        if num_id is not None:
            key = num_id.get(WORD+"val")
            level = styles[key]
            counts[key] += 1
            template = level.find(WORD+"lvlText").get(WORD+"val")
            format_name = level.find(WORD+"numFmt").get(WORD+"val")
            if format_name == "decimal":
                prefix = template.replace("%1", str(counts[key]))
            elif format_name == "bullet":
                # The Word example uses Symbol's bullet in the private-use range.
                prefix = template.replace("\uf0b7", "•")
            else:
                raise ValueError("Unexpected list numbering in the Word example")
        paragraphs.append(prefix + "".join(n.text or "" for n in p.iter(WORD+"t")))
    return paragraphs


def odf_paragraphs(archive: ZipFile) -> list[str]:
    root = xml_member(archive, "content.xml")
    styles = {e.get(STYLE+"name"): e[0] for e in root.iter(ODF+"list-style")}
    markers = {}
    for group in root.iter(ODF+"list"):
        level = styles[group.get(ODF+"style-name")]
        for index, item in enumerate(group.findall(ODF+"list-item"), 1):
            first = item.find(ODF+"p")
            if level.tag == ODF+"list-level-style-bullet":
                markers[first] = level.attrib[ODF+"bullet-char"]
            elif level.get(STYLE+"num-format") == "1":
                markers[first] = str(index) + level.get(STYLE+"num-suffix", "")
            else:
                raise ValueError("Unexpected list numbering in the OpenOffice example")
    return [markers.get(n, "") + "".join(n.itertext()) for n in root.iter() if n.tag in {ODF+"h", ODF+"p"}]


def author_text(path: Path) -> str:
    with ZipFile(path) as archive:
        return "".join(word_paragraphs(archive) if path.suffix == ".docx" else odf_paragraphs(archive))


def compact(text: str) -> str:
    return "".join(text.split())


def compare(path: Path, original: Path) -> bool:
    raw = path.read_bytes()
    text, report = project(raw, extract_document(raw))
    actual = "".join(text[slice(*block["markdown_range"])]
                     for page in report["pages"] for block in page["blocks"])
    candidate = compact(actual)
    expected = compact(author_text(original))
    match = bool(expected) and candidate == expected
    print(f"{path.name}  PDF SHA-256 {sha256(raw).hexdigest()}")
    print(f"{original.name}  authoring SHA-256 {sha256(original.read_bytes()).hexdigest()}")
    print(f"{len(report['pages'])} pages, {len(candidate)}/{len(expected)} nonspace characters, "
          f"ordered comparison {'passed' if match else 'failed'}")
    print("Page decisions", [p["method"] for p in report["pages"]])
    return match


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Local folder containing the two PDF3 source/PDF pairs")
    folder = parser.parse_args().folder
    results = []
    for kind, ext in [("word", ".docx"), ("oo", ".odt")]:
        stem = folder / f"reading-order-2cols-{kind}"
        results.append(compare(stem.with_suffix(".pdf"), stem.with_suffix(ext)))
    raise SystemExit(0 if all(results) else 1)
