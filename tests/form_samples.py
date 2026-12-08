from io import BytesIO
from reportlab.pdfgen.canvas import Canvas


def form_pages() -> bytes:
    output=BytesIO()
    doc=Canvas(output,pagesize=(360,280),invariant=True)
    for field in ("Unit","Area"):
        doc.drawString(28,240,field)
        doc.acroForm.textfield(name=field,value="OLD",x=30,y=170,width=200,height=30,maxlen=16)
        doc.showPage()
    doc.save()
    return output.getvalue()
