from contextlib import closing
from io import BytesIO
from math import ceil, floor

from PIL import Image, ImageChops
import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject, TextStringObject
import pytest
from reportlab.pdfgen.canvas import Canvas

from azeo_document_studio.pdf_viewer import document_text, outline, page_layer, raster
from test_document_model import landmark_pdf


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_visible_glyphs_align_with_raster(rotation):
    with closing(pdfium.PdfDocument(landmark_pdf(rotation, 2))) as doc:
        assert document_text(doc) == ["Q", "Café -0.82\nCafé -0.82", ""]
        layer = page_layer(doc, 0)
        [(value, box)] = layer["glyphs"]
        assert value == "Q"
        with Image.open(BytesIO(raster(doc, 0, "preview"))) as image:
            # The only black ink on this cropped page is Q. The separate landmark is red.
            red = image.convert("RGB").getchannel("R").point(lambda n: 255 if n < 110 else 0)
            ink = red.getbbox()
            expected = [floor(box[0]*1.5), floor(box[1]*1.5), ceil(box[2]*1.5), ceil(box[3]*1.5)]
            assert ink == pytest.approx(expected, abs=1)


def test_tiles_join_and_edges_stay_bounded():
    file = BytesIO()
    canvas = Canvas(file, pagesize=(787.5, 502.5))
    canvas.line(0, 0, 780, 502)
    canvas.drawString(376, 119, "Cross both tile boundaries")
    canvas.save()
    with closing(pdfium.PdfDocument(file.getvalue())) as doc, closing(doc[0]) as page:
        with closing(page.render(scale=2)) as bitmap:
            expected = bitmap.to_pil().convert("RGB")
        for row in range(2):
            for column in range(3):
                x, y = column*768, row*768
                with Image.open(BytesIO(raster(doc, 0, "tile", column, row))) as tile:
                    box = (x, y, min(x+768, expected.width), min(y+768, expected.height))
                    diff = ImageChops.difference(tile.convert("RGB"), expected.crop(box))
                    # PDFium clips the diagonal at each bitmap boundary before antialiasing.
                    assert max(high for _, high in diff.getextrema()) <= 2
                    if row == 1:
                        # At this height the diagonal is left of the text across the seam.
                        assert diff.crop((max(0, 700-x), 0, tile.width, tile.height)).getbbox() is None
        with Image.open(BytesIO(raster(doc, 0, "thumbnail"))) as thumb:
            assert max(thumb.size) == 128
        for col, row in [(3, 0), (-1, 0), (0, 64)]:
            with pytest.raises(ValueError):
                raster(doc, 0, "tile", col, row)


def test_nested_outline_and_external_action():
    writer = PdfWriter()
    writer.append_pages_from_reader(PdfReader(BytesIO(landmark_pdf())))
    parent = writer.add_outline_item("Calibration", 0)
    writer.add_outline_item("Measurements", 1, parent)
    item = writer.add_outline_item("External", 2)
    item.get_object()[NameObject("/A")] = DictionaryObject({
        NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject("https://example.invalid/")
    })
    output = BytesIO()
    writer.write(output)
    with closing(pdfium.PdfDocument(output.getvalue())) as doc:
        assert outline(doc) == [
            {"title": "Calibration", "level": 0, "page": 0},
            {"title": "Measurements", "level": 1, "page": 1},
            {"title": "External", "level": 0, "page": None},
        ]
