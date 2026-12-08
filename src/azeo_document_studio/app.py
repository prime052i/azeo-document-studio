"""Loopback-only development UI. Requests require an ephemeral session token."""
from pathlib import Path
from io import BytesIO
import secrets, logging, tempfile, uuid, os, threading
from fastapi import FastAPI, UploadFile, File, Header, HTTPException, Depends
from fastapi.responses import HTMLResponse, Response, JSONResponse
from pydantic import BaseModel, SecretStr, Field
from markdown_it import MarkdownIt
from . import core
from .pdf_edit import Merge, apply_edit, parse_edit

log=logging.getLogger(__name__)
app=FastAPI(title='Azeo Document Studio',version='0.1.0',docs_url=None,redoc_url=None,openapi_url=None)
TOKEN=secrets.token_urlsafe(32)
WORK=tempfile.TemporaryDirectory(prefix='azeo-studio-')
ROOT=Path(WORK.name)
WEB=Path(__file__).parent/'web'
LOCK=threading.RLock()

def auth(x_azeo_token:str=Header(default='')):
    if not secrets.compare_digest(x_azeo_token,TOKEN):raise HTTPException(403,'Invalid session')

def data(id:str):
    try: key=str(uuid.UUID(id))
    except ValueError:raise HTTPException(404,'Unknown document')
    path=ROOT/(key+'.pdf')
    if not path.is_file():raise HTTPException(404,'Unknown document')
    return path.read_bytes()

@app.exception_handler(ValueError)
async def invalid(request,exc):return JSONResponse({'detail':str(exc)},status_code=400)

@app.get('/',response_class=HTMLResponse)
def home():
    from .pdf_signatures import available as signing_available
    from .docling_layout import available
    from .ocr_models import LANGUAGES, available_languages
    ocr_choices = "".join(f'<option value="ocr-{code}">Searchable PDF ({LANGUAGES[code]})</option>'
                          for code in available_languages())
    layout_choice = '<option value="layout-md">Markdown package with native reading order</option>' if available() else ""
    return HTMLResponse((WEB/'index.html').read_text().replace('__SESSION_TOKEN__',TOKEN).replace('__SIGNATURE_BUTTON__','<button id="signatures" disabled>Certificates…</button>' if signing_available() else '').replace('__LAYOUT_OPTION__', layout_choice + ocr_choices),headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"})

@app.post('/api/documents',dependencies=[Depends(auth)])
def upload(file:UploadFile=File(...)):
    raw=file.file.read(core.MAX_BYTES+1); r=core.inspect(raw)
    with LOCK:
        if len(list(ROOT.glob('*.pdf')))>=8:raise HTTPException(429,'Session document limit reached; restart studio')
        id=str(uuid.uuid4()); (ROOT/(id+'.pdf')).write_bytes(raw)
    return {'id':id,'pages':len(r.pages),'name':Path(file.filename or 'document.pdf').name}

@app.delete('/api/documents/{id}',dependencies=[Depends(auth)])
def delete(id:str):
    data(id); (ROOT/(str(uuid.UUID(id))+'.pdf')).unlink(missing_ok=True);return {'deleted':True}

@app.get('/api/documents/{id}/page/{index}',dependencies=[Depends(auth)])
def page(id:str,index:int):return Response(core.render(data(id),index),media_type='image/png')

@app.get('/api/documents/{id}/text',dependencies=[Depends(auth)])
def text(id:str):
    p=core.extract(data(id));return {'pages':p,'markdown':core.markdown(p)}

@app.get('/api/documents/{id}/export/{fmt}',dependencies=[Depends(auth)])
def export(id:str,fmt:str,mode:str='editable'):
    result,ext=core.convert(data(id),fmt,mode);return Response(result,media_type='application/octet-stream',headers={'Content-Disposition':f'attachment; filename="document.{ext}"'})

class PageOp(BaseModel):
    indices:list[int]; rotation:int=0
@app.post('/api/documents/{id}/organize',dependencies=[Depends(auth)])
def organize(id:str,op:PageOp):return Response(core.manipulate(data(id),op.indices,op.rotation),media_type='application/pdf')

@app.get("/api/documents/{id}/layers", dependencies=[Depends(auth)])
def layer_info(id: str):
    from .pdf_layers import catalog_info
    return catalog_info(data(id))


@app.get("/api/documents/{id}/objects/{index}", dependencies=[Depends(auth)])
def editable_objects(id: str, index: int):
    from .pdf_objects import page_objects
    return page_objects(data(id), index)


class PdfEditRequest(BaseModel):
    edit: dict[str, object]
    additional_document_id: str | None = None


@app.post('/api/documents/{id}/edited-copy', dependencies=[Depends(auth)])
def edited_copy(id: str, request: PdfEditRequest) -> Response:
    edit = parse_edit(request.edit)
    if isinstance(edit, Merge) != (request.additional_document_id is not None):
        raise ValueError("Merge requires a second open document")
    other = data(request.additional_document_id) if request.additional_document_id else None
    result = apply_edit(data(id), edit, other)
    return Response(result, media_type='application/pdf',
                    headers={'Content-Disposition': 'attachment; filename="edited-copy.pdf"'})


class SigningRequest(BaseModel):
    identity: SecretStr
    passphrase: SecretStr


class VerificationRequest(BaseModel):
    root: str | None = None
    crl: str | None = None


def credential_bytes(value: str) -> bytes:
    import base64
    if len(value)>2_800_000:
        raise ValueError("Credential exceeds the size limit")
    try:
        return base64.b64decode(value,validate=True)
    except ValueError as exc:
        raise ValueError("Invalid credential encoding") from exc


@app.post("/api/documents/{id}/signed-copy",dependencies=[Depends(auth)])
def signed_copy(id: str, body: SigningRequest) -> Response:
    from .pdf_signatures import sign_copy
    output=sign_copy(data(id),credential_bytes(body.identity.get_secret_value()),body.passphrase.get_secret_value())
    return Response(output,media_type="application/pdf",headers={"Cache-Control":"no-store"})


@app.post("/api/documents/{id}/verify-signatures",dependencies=[Depends(auth)])
def signature_report(id: str, body: VerificationRequest):
    from .pdf_signatures import verify
    return verify(data(id),credential_bytes(body.root) if body.root else None,credential_bytes(body.crl) if body.crl else None)


class RegionInput(BaseModel):
    page: int
    rect: tuple[float,float,float,float]


class RedactRequest(BaseModel):
    regions: list[RegionInput] = Field(min_length=1,max_length=256)


class ProtectRequest(BaseModel):
    user_password: SecretStr
    owner_password: SecretStr
    allow_print: bool = False
    allow_copy: bool = False


@app.post("/api/documents/{id}/redacted-copy",dependencies=[Depends(auth)])
def redact(id: str, body: RedactRequest) -> Response:
    from .pdf_privacy import Redaction, redacted_copy
    output=redacted_copy(data(id),[Redaction(r.page,r.rect) for r in body.regions])
    return Response(output,media_type="application/pdf",headers={"Cache-Control":"no-store"})


@app.post("/api/documents/{id}/encrypted-copy",dependencies=[Depends(auth)])
def protect(id: str, body: ProtectRequest) -> Response:
    from .pdf_privacy import encrypt_copy
    output=encrypt_copy(data(id),body.user_password.get_secret_value(),body.owner_password.get_secret_value(),
                        body.allow_print,body.allow_copy)
    return Response(output,media_type="application/pdf",headers={"Cache-Control":"no-store"})


class FormChanges(BaseModel):
    values: dict[str, str]
    flatten: bool = False


@app.get("/api/documents/{id}/fields", dependencies=[Depends(auth)])
def form_fields(id: str):
    from .pdf_forms import inspect_fields
    return inspect_fields(data(id))


@app.post("/api/documents/{id}/form-copy", dependencies=[Depends(auth)])
def filled_form(id: str, body: FormChanges) -> Response:
    from .pdf_forms import form_copy
    return Response(form_copy(data(id),body.values,body.flatten),media_type="application/pdf")


class ReviewRequest(BaseModel):
    operation: str
    text: str = ""
    pages: str = ""


@app.post("/api/documents/{id}/review-copy", dependencies=[Depends(auth)])
def review_pdf(id: str, body: ReviewRequest) -> Response:
    from .pdf_review import review_copy
    return Response(review_copy(data(id),body.operation,body.text,body.pages),media_type="application/pdf")


class PrintRequest(BaseModel):
    paper: str = "letter"
    layout: str = "single"
    pages: str = ""


class DraftPrintRequest(PrintRequest):
    text: str


def print_response(raw: bytes, request: PrintRequest, *, draft: bool = False) -> Response:
    from .print_layout import PrintSettings, print_sheets
    settings = PrintSettings(request.paper, request.layout, request.pages)
    return Response(print_sheets(raw, settings, typeset=draft), media_type="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="print-sheets.pdf"'})


@app.post("/api/documents/{id}/print", dependencies=[Depends(auth)])
def print_document(id: str, body: PrintRequest) -> Response:
    return print_response(data(id), body)


@app.post("/api/markdown/print", dependencies=[Depends(auth)])
def print_draft(body: DraftPrintRequest) -> Response:
    return print_response(body.text.encode("utf-8"), body, draft=True)


class MarkdownInput(BaseModel):
    text:str

@app.post('/api/office/import', dependencies=[Depends(auth)])
def office_import(file: UploadFile = File(...)):
    from .office_import import import_office
    extension = Path(file.filename or "").suffix.lower().lstrip(".")
    return import_office(file.file.read(32 * 1024 * 1024 + 1), extension)


@app.post('/api/markdown/publish/{fmt}', dependencies=[Depends(auth)])
def publish(fmt: str, body: MarkdownInput) -> Response:
    from .markdown_publish import publish_markdown
    result = publish_markdown(body.text, fmt)
    media = "text/html" if fmt == "html" else "application/epub+zip"
    return Response(result, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="document.{fmt}"',
        "X-Content-Type-Options": "nosniff",
    })

@app.post('/api/markdown/preview',dependencies=[Depends(auth)])
def preview(body:MarkdownInput):
    if len(body.text)>200_000:raise ValueError('Markdown too large')
    return {'html':MarkdownIt('commonmark',{'html':False}).enable('table').render(body.text)}
@app.post('/api/markdown/pdf',dependencies=[Depends(auth)])
def md_pdf(body:MarkdownInput):return Response(core.markdown_pdf(body.text),media_type='application/pdf')

@app.post("/api/documents/{id}/compare", dependencies=[Depends(auth)])
def compare_pdf(id: str, file: UploadFile = File(...)):
    from .pdf_compare import compare
    return compare(data(id), file.file.read(core.MAX_BYTES + 1))


def main():
    import uvicorn, webbrowser
    logging.basicConfig(level=logging.INFO)
    threading.Timer(1,lambda:webbrowser.open('http://127.0.0.1:8765')).start()
    uvicorn.run(app,host='127.0.0.1',port=8765,access_log=False)
