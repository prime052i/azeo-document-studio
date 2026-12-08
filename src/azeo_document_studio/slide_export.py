"""Build PowerPoint slides with editable primitives and per-slide PDF evidence."""
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from math import ceil

from lxml import etree
import pdfplumber
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.util import Pt

from .document_model import PageGeometry
from .native_pdf import inspect
from .pdf_renderer import render
from .slide_model import Drawing, Label, VisualFallback, primitives


def _shape(slide, item: Label | Drawing, scale: float, dx: float, dy: float):
    x0,y0,x1,y1 = item.bounds
    x,y = Pt(dx+x0*scale),Pt(dy+y0*scale)
    w,h = Pt((x1-x0)*scale),Pt((y1-y0)*scale)
    if isinstance(item,Label):
        size = item.size*scale
        shape = slide.shapes.add_textbox(x,Pt(dy+y0*scale-.11*size),w+Pt(.3*size),h+Pt(.3*size))
        frame = shape.text_frame
        frame.margin_top=frame.margin_bottom=frame.margin_left=frame.margin_right=0
        frame.vertical_anchor=MSO_ANCHOR.TOP
        frame.word_wrap=False
        frame.auto_size=MSO_AUTO_SIZE.NONE
        paragraph=frame.paragraphs[0]
        paragraph.space_before=paragraph.space_after=Pt(0)
        run=paragraph.add_run()
        run.text=item.text
        font=run.font
        font.name,font.size,font.bold,font.italic=item.font,Pt(size),item.bold,item.italic
        font.color.rgb=RGBColor(*item.color)
        return shape,"text"
    if item.kind=="rect":
        shape=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,x,y,w,h)
        if item.fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb=RGBColor(*item.fill)
        else:
            shape.fill.background()
        # The default shape style references an Office theme shadow. Remove it
        # because this rectangle already owns its explicit paint properties.
        style=shape._element.xpath("./p:style")
        if style:
            shape._element.remove(style[0])
    else:
        ax,ay,bx,by=item.endpoints
        shape=slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Pt(dx+ax*scale),Pt(dy+ay*scale),
                                         Pt(dx+bx*scale),Pt(dy+by*scale))
    if item.stroke:
        shape.line.color.rgb=RGBColor(*item.stroke)
        shape.line.width=Pt(item.width*scale)
    else:
        shape.line.fill.background()
    return shape,item.kind


def editable_slides(data: bytes) -> bytes:
    reader=inspect(data)
    deck=Presentation()
    source=etree.Element("presentation",version="1.0.0",source_sha256=sha256(data).hexdigest())
    image_bytes = pixels = count = 0
    with pdfplumber.open(BytesIO(data)) as native:
        if len(native.pages)!=len(reader.pages):
            raise ValueError("PDF readers disagree on slide count")
        for number,(raw,parsed) in enumerate(zip(reader.pages,native.pages),1):
            with closing(parsed):
                geom=PageGeometry.from_pdf(tuple(map(float,raw.mediabox)),tuple(map(float,raw.cropbox)),
                                           raw.rotation,float(raw.user_unit))
                if number==1:
                    # OOXML sets one global slide size. Keep the first aspect
                    # ratio within PowerPoint's 1–56 inch page constraints.
                    factor=min(1.,4032/max(geom.width,geom.height))
                    factor=max(factor,72/min(geom.width,geom.height))
                    if max(geom.width,geom.height)*factor>4032:
                        raise ValueError("Page aspect ratio exceeds PowerPoint slide limits")
                    deck.slide_width,deck.slide_height=Pt(geom.width*factor),Pt(geom.height*factor)
                sw,sh=deck.slide_width.pt,deck.slide_height.pt
                scale=min(sw/geom.width,sh/geom.height)
                dx,dy=(sw-geom.width*scale)/2,(sh-geom.height*scale)/2
                pixels += ceil(geom.width/geom.user_unit*1.5)*ceil(geom.height/geom.user_unit*1.5)
                if pixels>120_000_000:
                    raise ValueError("Slide references exceed the pixel budget")
                png=render(data,number-1)
                image_bytes+=len(png)
                if image_bytes>96*1024*1024:
                    raise ValueError("Slide evidence exceeds 96 MiB")
                slide=deck.slides.add_slide(deck.slide_layouts[6])
                image_part,_=slide.part.get_or_add_image_part(BytesIO(png))
                entry=etree.SubElement(source,"slide",page=str(number),width=str(geom.width),height=str(geom.height),
                                       scale=str(scale),offset_x=str(dx),offset_y=str(dy),
                                       image=str(image_part.partname),sha256=sha256(png).hexdigest())
                try:
                    items=primitives(raw,parsed,geom)
                    if any(isinstance(i,Label) and not 1<=i.size*scale<=4000 for i in items):
                        raise VisualFallback("Font size exceeds editable PowerPoint bounds")
                    if count+len(items)>12_000:
                        raise VisualFallback("Document editable shape budget reached")
                except VisualFallback as reason:
                    picture=slide.shapes.add_picture(BytesIO(png),Pt(dx),Pt(dy),Pt(geom.width*scale),Pt(geom.height*scale))
                    entry.set("mode","page_image")
                    entry.set("review",str(reason))
                    etree.SubElement(entry,"shape",id=str(picture.shape_id),kind="page_image")
                    slide.notes_slide.notes_text_frame.text=f"Source PDF page {number}. {reason}."
                    continue
                entry.set("mode","editable")
                count+=len(items)
                for item in items:
                    shape,kind=_shape(slide,item,scale,dx,dy)
                    etree.SubElement(entry,"shape",id=str(shape.shape_id),kind=kind,
                                     bounds=" ".join(format(v,".8g") for v in item.bounds))
                slide.notes_slide.notes_text_frame.text=f"Source PDF page {number}. Editable native text and geometry."
    part=Part(PackURI("/customXml/azeo-slide-map.xml"),"application/xml",deck.part.package,
              etree.tostring(source,encoding="UTF-8",xml_declaration=True))
    deck.part.relate_to(part,RT.CUSTOM_XML)
    output=BytesIO()
    deck.save(output)
    if output.tell()>100*1024*1024:
        raise ValueError("PowerPoint output exceeds 100 MiB")
    return output.getvalue()
