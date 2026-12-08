"""Publish a Markdown draft with passive content and no external resources."""
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

from lxml import etree
from markdown_it import MarkdownIt

XHTML = "http://www.w3.org/1999/xhtml"
CONTAINER = b'''<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>'''


def _render(source: str) -> tuple[str, str, list[tuple[str, str]]]:
    if len(source) > 200_000:
        raise ValueError("Markdown exceeds the publication limit")
    renderer = MarkdownIt("commonmark", {"html": False, "xhtmlOut": True}).enable("table")
    tokens = renderer.parse(source)
    headings = []
    expanded = 0
    for index, token in enumerate(tokens):
        if token.type == "inline":
            # Keep link text and destinations visible, without emitting actionable URLs.
            links = []
            for child in token.children or []:
                expanded += len(child.content) + sum(len(str(v)) for v in child.attrs.values()) + 16
                if expanded > 1_000_000:
                    raise ValueError("Expanded Markdown exceeds the publication limit")
                if child.type == "link_open":
                    links.append(child.attrGet("href") or "")
                    child.tag = "span"
                    child.attrs.clear()
                elif child.type == "link_close":
                    child.type, child.tag, child.nesting = "html_inline", "", 0
                    child.content = "</span> (" + escape(links.pop()) + ")"
                elif child.type == "image":
                    child.type, child.tag = "text", ""
                    child.content = f"[Image: {child.content or 'untitled'} — {child.attrGet('src') or 'unknown source'}]"
                    child.children = None
                    child.attrs.clear()
        if token.type == "heading_open":
            anchor = "heading-" + str(len(headings) + 1)
            token.attrSet("id", anchor)
            headings.append((anchor, tokens[index + 1].content.strip() or "Heading"))
    body = renderer.renderer.render(tokens, renderer.options, {})
    title = headings[0][1] if headings else "Document"
    return title, body, headings


def _xhtml(title: str, body: str) -> str:
    return (f'<html xmlns="{XHTML}" xml:lang="und" lang="und"><head><title>{escape(title)}</title>'
            f'</head><body>{body}</body></html>')


def publish_markdown(source: str, fmt: str) -> bytes:
    if fmt not in {"html", "epub"}:
        raise ValueError("Choose HTML or EPUB publication")
    title, body, headings = _render(source)
    content = _xhtml(title, body)
    try:
        etree.fromstring(content.encode("utf-8"), etree.XMLParser(no_network=True))
    except (etree.XMLSyntaxError, UnicodeEncodeError) as exc:
        raise ValueError("Markdown contains characters unsuitable for publication") from exc
    if fmt == "html":
        head = '<meta charset="utf-8"/><meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; base-uri &apos;none&apos;; form-action &apos;none&apos;"/>'
        return ("<!doctype html>\n" + content.replace("<head>", "<head>" + head, 1)).encode()
    identifier = sha256(source.encode()).hexdigest()
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    package = f'''<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="pub-id">urn:sha256:{identifier}</dc:identifier><dc:title>{escape(title)}</dc:title>
<dc:language>und</dc:language><meta property="dcterms:modified">{modified}</meta></metadata>
<manifest><item id="content" href="document.xhtml" media-type="application/xhtml+xml"/>
<item id="navigation" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/></manifest>
<spine><itemref idref="content"/></spine></package>'''
    entries = "".join(f'<li><a href="document.xhtml#{anchor}">{escape(label)}</a></li>' for anchor, label in headings)
    nav = _xhtml("Contents", '<nav xmlns:epub="http://www.idpf.org/2007/ops" epub:type="toc"><h1>Contents</h1><ol>' +
                 (entries or '<li><a href="document.xhtml">Document</a></li>') + '</ol></nav>')
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", "application/epub+zip", ZIP_STORED)
        archive.writestr("META-INF/container.xml", CONTAINER)
        archive.writestr("EPUB/package.opf", package)
        archive.writestr("EPUB/nav.xhtml", nav)
        archive.writestr("EPUB/document.xhtml", content)
    return output.getvalue()
