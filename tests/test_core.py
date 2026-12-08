from io import BytesIO
import zipfile, json
import pytest
from reportlab.pdfgen import canvas
from pypdf import PdfReader
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from fastapi.testclient import TestClient
from azeo_document_studio import core
from azeo_document_studio.app import app,TOKEN

@pytest.fixture
def pdf():
    b=BytesIO(); c=canvas.Canvas(b); c.drawString(72,740,'Engineering test: gain -0.82');
    for x in (72,172,272):c.line(x,600,x,660)
    for y in (600,630,660):c.line(72,y,272,y)
    c.drawString(80,642,'Tag');c.drawString(180,642,'Gain');c.drawString(80,612,'CV1');c.drawString(180,612,'-0.82');c.showPage();c.drawString(72,740,'Second page');c.save();return b.getvalue()

def test_extract(pdf):
    p=core.extract(pdf);assert len(p)==2;assert '-0.82' in p[0]['text'];assert p[0]['tables'];assert core.render(pdf,0).startswith(b'\x89PNG')

def test_markdown(pdf):
    b,e=core.convert(pdf,'md');assert e=='zip'
    with zipfile.ZipFile(BytesIO(b)) as z:
        assert z.read('source.pdf')==pdf; assert b'-0.82' in z.read('document.md');assert 'assets/page_0002.png' in z.namelist();assert json.loads(z.read('manifest.json'))['page_count']==2
@pytest.mark.parametrize('mode',['editable','visual'])
def test_word(pdf,mode):
    b,e=core.convert(pdf,'docx',mode);d=Document(BytesIO(b));assert e=='docx';assert len(d.inline_shapes)==(2 if mode=='visual' else 0)
    if mode=='editable':assert len(d.tables)>=1

def test_excel(pdf):
    b,e=core.convert(pdf,'xlsx'); w=load_workbook(BytesIO(b));assert e=='xlsx';assert w['P1_T1']['B2'].value=='-0.82'
@pytest.mark.parametrize('mode',['editable','visual'])
def test_ppt(pdf,mode):
    b,e=core.convert(pdf,'pptx',mode);r=Presentation(BytesIO(b));assert len(r.slides)==2;assert len(r.slides[0].shapes)==1
    if mode=='editable':assert '-0.82' in r.slides[0].notes_slide.notes_text_frame.text

def test_organize(pdf):
    b=core.manipulate(pdf,[1,0],90);r=PdfReader(BytesIO(b));assert 'Second page' in r.pages[0].extract_text();assert r.pages[0].rotation==90

def test_invalid():
    with pytest.raises(ValueError):core.inspect(b'bad')
    with pytest.raises(ValueError):core.markdown_pdf('x'*200001)

def test_api(pdf):
    c=TestClient(app);h={'X-Azeo-Token':TOKEN};assert c.post('/api/documents',files={'file':('t.pdf',pdf)}).status_code==403
    r=c.post('/api/documents',files={'file':('t.pdf',pdf)},headers=h);assert r.status_code==200; i=r.json()['id'];assert c.get(f'/api/documents/{i}/page/0',headers=h).status_code==200;assert c.get(f'/api/documents/{i}/export/xlsx',headers=h).status_code==200;assert c.delete(f'/api/documents/{i}',headers=h).status_code==200

def test_preview():
    c=TestClient(app);h={'X-Azeo-Token':TOKEN};r=c.post('/api/markdown/preview',json={'text':'# Heading\n<script>alert(1)</script>'},headers=h);assert '<h1>' in r.json()['html'];assert '<script>' not in r.json()['html'];assert core.markdown_pdf('# Heading').startswith(b'%PDF')
