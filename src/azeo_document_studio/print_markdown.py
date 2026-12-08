"""Typeset a passive Markdown report with bounded, embedded text and tables."""
from collections.abc import KeysView
from functools import partial
from importlib.resources import files
from io import BytesIO
from threading import Lock
from xml.sax.saxutils import escape

from lxml import etree
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.platypus.doctemplate import LayoutError

from .markdown_publish import publish_markdown

_FONT_LOCK = Lock()


def _fonts() -> KeysView[int]:
    with _FONT_LOCK:
        for name, file in (("AzeoVera", "Vera.ttf"), ("AzeoVeraBold", "VeraBd.ttf")):
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, str(files("reportlab").joinpath("fonts", file))))
        return pdfmetrics.getFont("AzeoVera").face.charWidths.keys()


def typeset_markdown(source: str, paper: tuple[float, float]) -> bytes:
    html = etree.HTML(publish_markdown(source, "html"))
    body = html.find("body")
    chars = _fonts()
    if any(ord(ch) not in chars for text in body.itertext() for ch in text if not ch.isspace()):
        raise ValueError("Print font lacks a character in this Markdown draft")
    if sum(1 for _ in body.iter()) > 6000:
        raise ValueError("Markdown print layout exceeds the block limit")
    text = ParagraphStyle("Body", fontName="AzeoVera", fontSize=10.5, leading=15, spaceAfter=6)
    heading = ParagraphStyle("Heading", parent=text, fontName="AzeoVeraBold", spaceBefore=9, keepWithNext=1)
    story = []
    width = paper[0] - 96

    def words(node) -> str:
        parts = [escape(node.text or "")]
        for child in node:
            parts.append("<br/>" if child.tag == "br" else words(child))
            parts.append(escape(child.tail or ""))
        return "".join(parts)

    def blocks(node, depth: int = 0) -> None:
        for child in node:
            tag = child.tag
            if tag == "table":
                rows = [[Paragraph(words(c) or " ", text) for c in tr if c.tag in {"td","th"}]
                        for tr in child.iter("tr")]
                columns = max((len(row) for row in rows), default=0)
                if not 1 <= columns <= 12 or len(rows) > 2000:
                    raise ValueError("Typeset tables support 1–12 columns and up to 2,000 rows")
                table = Table(rows, colWidths=[width / columns] * columns, repeatRows=1, splitInRow=1)
                table.setStyle(TableStyle([("GRID",(0,0),(-1,-1),.4,colors.grey),
                                           ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8eef3")),
                                           ("VALIGN",(0,0),(-1,-1),"TOP")]))
                story.extend([table, Spacer(1,8)])
            elif tag in {"ul","ol"}:
                start = int(child.get("start", "1"))
                for index, item in enumerate(child):
                    prefix = f"{start+index}. " if tag == "ol" else "• "
                    lead = escape(item.text or "")
                    for inline in item:
                        if inline.tag not in {"ul","ol"}:
                            lead += words(inline) + " "
                        lead += escape(inline.tail or "")
                    style = ParagraphStyle("List", parent=text, leftIndent=10*(depth+1))
                    story.append(Paragraph(prefix+lead,style))
                    for nested in item:
                        if nested.tag in {"ul","ol"}:
                            wrapper = etree.Element("div")
                            wrapper.append(etree.fromstring(etree.tostring(nested,with_tail=False)))
                            blocks(wrapper, depth+1)
            elif tag in {"h1","h2","h3","h4","h5","h6"}:
                size = 21 - 1.7 * int(tag[1])
                story.append(Paragraph(words(child), ParagraphStyle(tag,parent=heading,fontSize=size,leading=size+5)))
            elif tag in {"blockquote","div"}:
                blocks(child, depth+1)
            elif tag == "hr":
                story.append(Spacer(1,10))
            elif tag == "pre":
                for line in "".join(child.itertext()).splitlines():
                    story.append(Paragraph(escape(line.expandtabs(4)).replace(" ", "&#160;") or " ", text))
            else:
                story.append(Paragraph(words(child) or " ", text))
    blocks(body)
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=paper, leftMargin=42, rightMargin=42, topMargin=42,
                                 bottomMargin=42, title="Markdown report", invariant=True)
    try:
        document.build(story or [Spacer(1,1)], canvasmaker=partial(Canvas, pageCompression=1))
    except LayoutError as exc:
        raise ValueError("A Markdown block does not fit the selected print template") from exc
    return output.getvalue()
