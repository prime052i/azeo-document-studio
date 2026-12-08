from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject, DecodedStreamObject
from reportlab.pdfgen.canvas import Canvas


def drawn(lines=None, rectangle=(20, 40, 60, 30)):
    stream = BytesIO()
    pdf = Canvas(stream, pagesize=(300, 400), invariant=True)
    pdf.setFont("Helvetica", 12)
    for value, x, y in (lines if lines is not None else [("Old line", 20, 350)]):
        pdf.drawString(x, y, value)
    pdf.setFillColorRGB(.1, .4, .8)
    pdf.rect(*rectangle, fill=1, stroke=0)
    pdf.setFillColorRGB(0, 0, 0)
    pdf.drawString(180, 30, "Unchanged")
    pdf.showPage()
    pdf.drawString(20, 350, "Control page")
    pdf.save()
    return stream.getvalue()


def layered():
    writer = PdfWriter(clone_from=PdfReader(BytesIO(drawn())))
    group = writer._add_object(DictionaryObject({NameObject("/Type"):NameObject("/OCG"),
                                                 NameObject("/Name"):TextStringObject("Blue rectangle")}))
    writer.root_object[NameObject("/OCProperties")] = DictionaryObject({
        NameObject("/OCGs"):ArrayObject([group]),
        NameObject("/D"):DictionaryObject({NameObject("/Order"):ArrayObject([group])})})
    page = writer.pages[0]
    page["/Resources"][NameObject("/Properties")] = DictionaryObject({NameObject("/Blue"):group})
    content = page.get_contents()
    content.set_data(content.get_data().replace(b"n 20 40 60 30 re f*", b"/OC /Blue BDC n 20 40 60 30 re f* EMC"))
    page.replace_contents(content)
    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


def xfa_fixture():
    writer = PdfWriter(clone_from=PdfReader(BytesIO(drawn())))
    packet = DecodedStreamObject()
    packet.set_data(b"<template/>")
    writer.root_object[NameObject("/AcroForm")] = DictionaryObject({
        NameObject("/Fields"):ArrayObject(),NameObject("/XFA"):writer._add_object(packet)})
    stream = BytesIO()
    writer.write(stream)
    return stream.getvalue()
