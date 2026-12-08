"""Produce editable Word blocks or a page-sized visual reconstruction."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from math import ceil, floor
from statistics import median

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.shared import Inches, Pt
from lxml import etree
from PIL import Image

from .document_model import Box, NativePage, NativeTable, PageGeometry
from .native_pdf import extract_document, inspect
from .equation_word import append_office_math
from .equations import Equation, Fraction
from .figure_regions import Figure
from .pdf_renderer import render

MAX_IMAGE_BYTES = 96*1024*1024
MAX_RENDER_PIXELS = 120_000_000


def _page_anchor(paragraph, blob: bytes, geometry: PageGeometry, number: int) -> None:
    shape = paragraph.add_run().add_picture(BytesIO(blob), width=Pt(geometry.width), height=Pt(geometry.height))
    inline = shape._inline
    inline.docPr.set("descr",f"Original PDF page {number}")
    anchor = OxmlElement("wp:anchor")
    for name, value in {"simplePos":"0","relativeHeight":"0","behindDoc":"1","locked":"0",
                        "layoutInCell":"1","allowOverlap":"1","distT":"0","distB":"0","distL":"0","distR":"0"}.items():
        anchor.set(name,value)
    pos = OxmlElement("wp:simplePos")
    pos.set("x","0")
    pos.set("y","0")
    anchor.append(pos)
    for axis in ("H","V"):
        position = OxmlElement("wp:position"+axis)
        position.set("relativeFrom","page")
        offset = OxmlElement("wp:posOffset")
        offset.text = "0"
        position.append(offset)
        anchor.append(position)
    for child in list(inline):
        if child.tag == qn("wp:docPr"):
            anchor.append(OxmlElement("wp:wrapNone"))
        anchor.append(child)
    inline.getparent().replace(inline,anchor)


class WordEvidence:
    def __init__(self, digest: str):
        self.xml = etree.Element("source",version="1.0.0",sha256=digest,coordinates="rotated_crop_top_left_pt")
        self.count = 0

    def block(self, paragraph, page: int, kind: str, source: str, bounds: Box, first_run=None) -> None:
        self.count += 1
        if self.count > 100_000:
            raise ValueError("Word block budget exceeded")
        target = f"AzeoBlock{self.count}"
        start, end = OxmlElement("w:bookmarkStart"), OxmlElement("w:bookmarkEnd")
        start.set(qn("w:id"),str(self.count))
        start.set(qn("w:name"),target)
        end.set(qn("w:id"),str(self.count))
        if first_run is None:
            paragraph._p.insert_element_before(start,"w:r","m:oMath")
        else:
            first_run.addprevious(start)
        paragraph._p.append(end)
        etree.SubElement(self.xml,"block",page=str(page),kind=kind,source=source,bookmark=target,
                         bounds=" ".join(format(n,".8g") for n in bounds))

    def attach(self, word) -> None:
        part = Part(PackURI("/customXml/azeo-source-map.xml"),"application/xml",
                    etree.tostring(self.xml,xml_declaration=True,encoding="UTF-8"),word.part.package)
        word.part.relate_to(part,RT.CUSTOM_XML)


def _finish(word, evidence: WordEvidence) -> bytes:
    evidence.attach(word)
    stream = BytesIO()
    word.save(stream)
    if stream.tell() > 100*1024*1024:
        raise ValueError("Word document exceeds 100 MiB")
    return stream.getvalue()


class _PageImages:
    def __init__(self, data: bytes):
        self.data = data
        self.pixels = self.bytes = 0

    def get(self, number: int, geometry: PageGeometry) -> bytes:
        count = ceil(geometry.width/geometry.user_unit*1.5)*ceil(geometry.height/geometry.user_unit*1.5)
        self.pixels += count
        if self.pixels > MAX_RENDER_PIXELS:
            raise ValueError("Word page images exceed the rendering budget")
        blob = render(self.data,number-1)
        self.bytes += len(blob)
        if self.bytes > MAX_IMAGE_BYTES:
            raise ValueError("Word page images exceed 96 MiB")
        return blob


def fixed_document(data: bytes) -> bytes:
    reader = inspect(data)
    word = Document()
    evidence = WordEvidence(sha256(data).hexdigest())
    images = _PageImages(data)
    for number, source in enumerate(reader.pages,1):
        geom = PageGeometry.from_pdf(tuple(map(float,source.mediabox)), tuple(map(float,source.cropbox)),
                                     source.rotation, float(source.user_unit))
        if min(geom.width,geom.height)<1 or max(geom.width,geom.height)>1584:
            raise ValueError("Source page dimensions exceed the fixed Word profile")
        section = word.sections[0] if number==1 else word.add_section(WD_SECTION_START.NEW_PAGE)
        section.page_width, section.page_height = Pt(geom.width), Pt(geom.height)
        section.left_margin = section.right_margin = section.top_margin = section.bottom_margin = Pt(0)
        section.header_distance = section.footer_distance = Pt(0)
        paragraph = word.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = Pt(1)
        _page_anchor(paragraph,images.get(number,geom),geom,number)
        evidence.block(paragraph,number,"page_image",f"p{number}",(0,0,geom.width,geom.height))
    return _finish(word,evidence)


def _contains(bounds: Box, child: Box) -> bool:
    return all((bounds[0]-1<=child[0],bounds[1]-1<=child[1],bounds[2]+1>=child[2],bounds[3]+1>=child[3]))


def _symbols(lines) -> Counter:
    return Counter(c for value in lines for c in value if not c.isspace())


def _add_table(word, table: NativeTable):
    cols = max(map(len,table.rows))
    if cols>63:
        raise ValueError("A source table exceeds Word's 63-column limit")
    result = word.add_table(rows=len(table.rows),cols=cols)
    result.style = "Table Grid"
    rows = result.rows
    if table.grid:
        span = table.grid.xs[-1]-table.grid.xs[0]
        result.autofit = False
        widths = [Inches(6.5*(b-a)/span) for a,b in zip(table.grid.xs,table.grid.xs[1:])]
        for col,width in zip(result.columns,widths):
            col.width = width
        for row in rows:
            for cell,width in zip(row.cells,widths):
                cell.width = width
    # Merge before inserting text to preserve blank covered slots.
    if table.grid:
        for cell in table.grid.cells:
            if cell.row_span>1 or cell.column_span>1:
                rows[cell.row].cells[cell.column].merge(rows[cell.row+cell.row_span-1].cells[cell.column+cell.column_span-1])
    for row,values in zip(rows,table.rows):
        for cell,value in zip(row.cells,values):
            if value:
                cell.text = value
    return rows[0].cells[0].paragraphs[0]


def _add_semantic_page(word, page: NativePage, evidence: WordEvidence, image: Image.Image, crop_budget: int) -> int:
    # Suppress the redundant line projection only when the table accounts for
    # every nonspace character on the enclosed lines.
    covered = set()
    events = []
    viewport = (0,0,page.geometry.width,page.geometry.height)
    for table in page.tables:
        if not _contains(viewport,table.bbox):
            continue
        lines = [l for l in page.lines if _contains(table.bbox,l.bbox)]
        if _symbols(l.text for l in lines)==_symbols(cell for row in table.rows for cell in row):
            covered.update(l.id for l in lines)
        events.append((table.bbox, table))
    for index, equation in enumerate(page.equations,1):
        if not equation.items:
            continue
        lines = [l for l in page.lines if _contains(equation.bounds,l.bbox)]
        tokens = [t.numerator+t.denominator if isinstance(t,Fraction) else t.text+t.sub+t.sup for t in equation.items]
        if lines and _symbols(l.text for l in lines)==_symbols(tokens):
            covered.update(l.id for l in lines)
            events.append((equation.bounds,(f"p{page.number}-eq{index}",equation)))
    if page.lines:
        events.extend((f.bbox,(f"p{page.number}-figure{i}",f)) for i,f in enumerate(page.figures,1))
    lines = [l for l in page.lines if l.id not in covered and _contains(viewport,l.bbox)]
    events.extend((l.bbox,l) for l in lines)
    body_height = median(l.bbox[3]-l.bbox[1] for l in lines) if lines else 0
    previous = None
    paragraph = None
    for bounds,item in sorted(events,key=lambda event:(event[0][1],event[0][0])):
        if isinstance(item,tuple):
            source_id, region = item
            if isinstance(region,Equation):
                target = word.add_paragraph()
                append_office_math(target,region)
                evidence.block(target,page.number,"equation",source_id,bounds)
            elif isinstance(region,Figure):
                sx, sy = image.width/page.geometry.width, image.height/page.geometry.height
                rect = (floor(bounds[0]*sx),floor(bounds[1]*sy),ceil(bounds[2]*sx),ceil(bounds[3]*sy))
                crop_budget -= (rect[2]-rect[0])*(rect[3]-rect[1])
                if crop_budget < 0:
                    raise ValueError("Word figure crops exceed the pixel budget")
                with image.crop(rect) as crop, BytesIO() as stream:
                    crop.save(stream,format="PNG")
                    stream.seek(0)
                    target = word.add_paragraph()
                    width = min(6.5,(bounds[2]-bounds[0])/72,7.5*crop.width/crop.height)
                    shape = target.add_run().add_picture(stream,width=Inches(width))
                    shape._inline.docPr.set("descr",f"Figure on source PDF page {page.number}")
                    evidence.block(target,page.number,"figure",source_id,bounds)
            previous = None
            continue
        if isinstance(item,NativeTable):
            target = _add_table(word,item)
            evidence.block(target,page.number,"table",item.id,bounds)
            previous = None
            continue
        height = bounds[3]-bounds[1]
        heading = body_height>0 and height >= 1.3*body_height and len(item.text)<=140
        continuation = (previous is not None and not heading and
                        abs(previous.bbox[0]-bounds[0])<2 and abs((previous.bbox[3]-previous.bbox[1])-height)<1 and
                        -1<=bounds[1]-previous.bbox[3]<=height*0.55 and
                        not previous.text.rstrip().endswith((".","!","?",":")))
        first_run = None
        if continuation:
            paragraph.add_run().add_break()
            first_run = paragraph.add_run(item.text)._r
        else:
            paragraph = word.add_paragraph(item.text,style="Heading 1" if heading else "Normal")
        evidence.block(paragraph,page.number,"heading" if heading else "native_line",item.id,bounds,first_run)
        previous = None if heading else item
    return crop_budget


def semantic_document(data: bytes) -> bytes:
    doc = extract_document(data,include_assets=True)
    crop_budget = 48_000_000
    word = Document()
    evidence = WordEvidence(doc.source_sha256)
    images = _PageImages(data)
    if sum(len(t.rows)*len(t.rows[0]) for p in doc.pages for t in p.tables) > 25_000:
        raise ValueError("Semantic Word tables exceed 25,000 cells")
    for page in doc.pages:
        if page.number>1:
            word.add_page_break()
        blob = images.get(page.number,page.geometry)
        with Image.open(BytesIO(blob)) as image:
            crop_budget = _add_semantic_page(word,page,evidence,image,crop_budget)
            width = min(6.5,7.5*image.width/image.height)
        # Keep one visible page reference for the reader to check inferred
        # structure, graphics, unresolved regions and scanned pages.
        if page.lines or page.tables:
            word.add_paragraph(f"Source page {page.number}",style="Caption")
        paragraph = word.add_paragraph()
        shape = paragraph.add_run().add_picture(BytesIO(blob),width=Inches(width))
        shape._inline.docPr.set("descr",f"Original PDF page {page.number}")
        evidence.block(paragraph,page.number,"page_image",f"p{page.number}",(0,0,page.geometry.width,page.geometry.height))
    return _finish(word,evidence)
