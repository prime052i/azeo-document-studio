from io import BytesIO
from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, NameObject
from reportlab.pdfbase import pdfmetrics
import pytest

from advanced_pdf_samples import drawn, layered, xfa_fixture
from azeo_document_studio.pdf_edit import apply_edit, parse_edit
from azeo_document_studio.pdf_layers import catalog_info
from azeo_document_studio.pdf_objects import page_objects
from azeo_document_studio.pdf_renderer import render


def pixels(data, page=0):
    with Image.open(BytesIO(render(data,page,1))) as image:
        return image.convert("RGB")


def test_reflow_and_vector_render_equivalence():
    source = drawn()
    items = page_objects(source, 0)
    text = next(i for i in items if i.text == "Old line")
    rectangle = next(i for i in items if i.kind == "rectangle")
    edit = {"kind":"reflow-object","page":0,"object_id":text.id,
            "text":"Alpha Beta Gamma","rect":[.1,.1,.35,.23]}
    result = apply_edit(source,parse_edit(edit))
    top = 360 - pdfmetrics.getAscentDescent("Helvetica",12)[0]
    reference = drawn([("Alpha Beta",30,top),("Gamma",30,top-14.4)])
    assert pixels(result).tobytes() == pixels(reference).tobytes()
    assert pixels(result,1).tobytes() == pixels(source,1).tobytes()
    assert "Alpha Beta\nGamma" in PdfReader(BytesIO(result)).pages[0].extract_text()
    with pytest.raises(ValueError,match="height"):
        apply_edit(source,parse_edit({**edit,"rect":[.1,.1,.35,.11]}))
    with pytest.raises(ValueError,match="wider"):
        apply_edit(source,parse_edit({**edit,"text":"W"*100}))
    move = {"kind":"rectangle-object","page":0,"object_id":rectangle.id,"rect":[.2,.6,.5,.8]}
    changed = apply_edit(source,parse_edit(move))
    assert pixels(changed).tobytes() == pixels(drawn(rectangle=(60,80,90,80))).tobytes()
    with pytest.raises(ValueError):
        apply_edit(changed,parse_edit(move))


def test_layer_visibility_preserves_content_and_xfa_is_inert():
    source = layered()
    info = catalog_info(source)
    [layer] = info["layers"]
    assert layer.name == "Blue rectangle" and layer.visible
    def toggle(data, layer, visible):
        return apply_edit(data,parse_edit({"kind":"layer","layer_id":layer.id,"visible":visible}))
    hidden = toggle(source,layer,False)
    [off] = catalog_info(hidden)["layers"]
    assert not off.visible
    assert ImageChops.difference(pixels(source),pixels(hidden)).getbbox() == (20,330,80,360)
    assert pixels(toggle(hidden,off,True)).tobytes() == pixels(source).tobytes()
    assert PdfReader(BytesIO(source)).pages[0].get_contents().get_data() == PdfReader(BytesIO(hidden)).pages[0].get_contents().get_data()
    writer = PdfWriter(clone_from=PdfReader(BytesIO(source)))
    writer.root_object["/OCProperties"]["/D"][NameObject("/Locked")] = ArrayObject([writer.root_object["/OCProperties"]["/OCGs"][0]])
    buf = BytesIO()
    writer.write(buf)
    with pytest.raises(ValueError,match="policy"):
        catalog_info(buf.getvalue())
    xfa = xfa_fixture()
    assert catalog_info(xfa)["xfa"] and not catalog_info(xfa)["layers"]
    with pytest.raises(ValueError):
        toggle(xfa,layer,False)
