from azeo_document_studio.pdf_compare import compare
from compare_samples import pages


def test_insert_delete_and_visual_bounds():
    a, b, c = ("Alpha", False), ("Beta", False), ("Gamma", False)
    source = pages(a, b, c)
    after = pages(("Title", False), a, ("Beta", True), c)
    rows = compare(source, after)
    assert [(r.before, r.after, r.status) for r in rows] == [
        (None, 1, "added"), (1, 2, "unchanged"), (2, 3, "changed"), (3, 4, "unchanged")]
    assert rows[2].text_changed is False and rows[2].visual_changed
    x, y, right, bottom = rows[2].pixel_bounds
    assert 0 < x < right < rows[2].preview_size[0] and 0 < y < bottom < 384
    assert compare(after, source)[0].status == "removed"


def test_ambiguous_replacement_and_duplicate():
    a, b, c = ("Alpha", False), ("Beta", False), ("Gamma", False)
    [changed] = compare(pages(a), pages(b))
    assert changed.text_changed and changed.visual_changed and not changed.size_changed
    assert [row.status for row in compare(pages(a, a), pages(a))] == ["ambiguous repeat", "removed"]
    rows = compare(pages(a, b), pages(c))
    assert [r.status for r in rows] == ["unpaired before", "unpaired before", "unpaired after"]


def test_hidden_text_change_preserves_display_pixels():
    from io import BytesIO
    from reportlab.pdfgen.canvas import Canvas

    def revision(label):
        stream = BytesIO()
        pdf = Canvas(stream, pagesize=(200, 280), invariant=True)
        pdf.drawString(10, 210, "Visible heading")
        text = pdf.beginText(15, 120)
        text.setTextRenderMode(3)
        text.textLine(label)
        pdf.drawText(text)
        pdf.save()
        return stream.getvalue()

    [row] = compare(revision("original"), revision("corrected"))
    assert row.text_changed and row.visual_changed is False
    assert row.pixel_bounds is None
