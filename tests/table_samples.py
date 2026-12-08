"""Ruled engineering table authored independently of the extraction geometry."""
from io import BytesIO

from reportlab.lib import colors
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Table, TableStyle


def measurement_tables(*, shifted: bool = False, changed_header: bool = False) -> bytes:
    output = BytesIO()
    canvas = Canvas(output, pagesize=(420, 400), invariant=True)
    for page in range(2):
        header = ["Station", "Value", "Unit", "Note"]
        if page and changed_header:
            header[0] = "Sensor"
        rows = [
            ["Calibration", "", "", ""], header,
            ["0007" if not page else "0008", "-1.20E-03" if not page else "+2.500", "mV", "line 1\nline 2"],
            ["", "-0.00", "mV", "=2+2" if not page else ""],
        ]
        table = Table(rows, colWidths=[70,100,65,105], rowHeights=[20,20,34,20])
        table.setStyle(TableStyle([
            ("SPAN", (0,0), (3,0)), ("SPAN", (0,2), (0,3)),
            ("GRID", (0,0), (-1,-1), 0.8, colors.black), ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
        ]))
        table.wrap(400, 400)
        table.drawOn(canvas, 34 + (12 if shifted and page else 0), 290 if page else 15)
        canvas.showPage()
    canvas.save()
    return output.getvalue()
