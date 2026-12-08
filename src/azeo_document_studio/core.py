"""Bounded, local PDF conversion baseline. Preserve page evidence; no OCR claims."""
from io import BytesIO
import re
from docx import Document
from docx.shared import Inches
from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Inches as PI
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from xml.sax.saxutils import escape

from .document_model import LegacyPage
from .markdown_package import cell, markdown, write_package
from .native_pdf import MAX_BYTES, MAX_PAGES, extract_document, inspect
from .pdf_edit import manipulate
from .pdf_renderer import MAX_PIXELS, render


def extract(data: bytes) -> list[LegacyPage]:
    return extract_document(data).legacy_pages()


def convert(data:bytes, fmt:str, mode:str='editable'):
    if fmt == "md" and mode in {"editable", "visual", "layout"}:
        return write_package(data, extract_document(data, include_assets=True), render, layout=mode == "layout"), "zip"
    if fmt == "pptx" and mode == "reconstruct":
        from .slide_export import editable_slides
        return editable_slides(data), "pptx"
    if fmt == "docx" and mode in {"semantic", "fixed"}:
        from .word_export import fixed_document, semantic_document
        return (fixed_document(data) if mode == "fixed" else semantic_document(data)), "docx"
    if fmt == "docx" and mode == "equations":
        from .equation_word import formula_document
        return formula_document(data, extract_document(data, include_equations=True), render), "docx"
    if fmt == "xlsx" and mode in {"typed-en-US","typed-de-DE"}:
        from .table_workbook import structured_workbook
        return structured_workbook(extract_document(data),pdf=data,locale="en-US" if mode=="typed-en-US" else "de-DE"), "xlsx"
    if fmt == "xlsx" and mode == "structured":
        from .table_workbook import structured_workbook
        return structured_workbook(extract_document(data)), "xlsx"
    if mode not in {"editable", "visual"}:
        raise ValueError("Unknown export mode for this format")
    pages=extract(data); out=BytesIO()
    if fmt=='docx':
        d=Document()
        for i,p in enumerate(pages):
            if i: d.add_page_break()
            d.add_heading(f"Source page {p['page']}",1)
            if mode=='editable':
                for line in p['text'].splitlines(): d.add_paragraph(line)
                for table in p['tables']:
                    if not table or not table[0]:continue
                    t=d.add_table(rows=0,cols=max(map(len,table))); t.style='Table Grid'
                    for row in table:
                        for c,v in zip(t.add_row().cells,row): c.text=v
            else: d.add_picture(BytesIO(render(data,i)),width=Inches(6))
        d.save(out); return out.getvalue(),'docx'
    if fmt=='xlsx':
        if mode=='visual':raise ValueError('Excel supports editable table export only')
        w=Workbook(); summary=w.active; summary.title='Index'; summary.append(['Page','Detected tables','Warnings'])
        for p in pages:
            summary.append([p['page'],len(p['tables']),'; '.join(p['warnings'])])
            for j,t in enumerate(p['tables'],1):
                s=w.create_sheet(f"P{p['page']}_T{j}")
                for row in t:
                    s.append(row)
                    for c in s[s.max_row]: c.data_type='s' # prevent formula execution
        w.save(out); return out.getvalue(),'xlsx'
    if fmt=='pptx':
        r=Presentation(); r.slide_width=PI(10); r.slide_height=PI(7.5)
        from PIL import Image
        for i,p in enumerate(pages):
            s=r.slides.add_slide(r.slide_layouts[6]); png=render(data,i)
            with Image.open(BytesIO(png)) as im: ratio=im.width/im.height
            width=min(10,7.5*ratio); height=width/ratio
            s.shapes.add_picture(BytesIO(png),PI((10-width)/2),PI((7.5-height)/2),width=PI(width),height=PI(height))
            if mode=='editable': s.notes_slide.notes_text_frame.text=p['text']
        r.save(out); return out.getvalue(),'pptx'
    raise ValueError('Unsupported format')

def markdown_pdf(text:str):
    if len(text)>200_000:raise ValueError('Markdown too large')
    # Basic printable text only; full Markdown typography uses browser print or future typesetter.
    buf=BytesIO(); styles=getSampleStyleSheet(); story=[]
    for line in text.splitlines():
        if not line.strip(): story.append(Spacer(1,6));continue
        heading=re.match(r'^(#{1,6})\s+(.*)$',line)
        story.append(Paragraph(escape(heading.group(2) if heading else line),styles['Heading1' if heading else 'BodyText']))
    SimpleDocTemplate(buf).build(story or [Paragraph(' ',styles['BodyText'])]);return buf.getvalue()
