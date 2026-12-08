from io import BytesIO
import json
from types import SimpleNamespace
from zipfile import ZipFile

from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
import pytest

from azeo_document_studio import core
from azeo_document_studio.app import TOKEN, app
from azeo_document_studio.table_grid import reconstruct, record
from azeo_document_studio.table_workbook import literal
from table_samples import measurement_tables


def test_reconstructed_grid_and_continuation_evidence():
    source = measurement_tables()
    document = core.extract_document(source)
    catalog = record(document)
    assert len(catalog["tables"]) == 1
    first, second = catalog["tables"][0]["fragments"]
    assert [(f["source_table"], f["page"], f["repeated_header_rows"]) for f in (first, second)] == [
        ("p1-table1", 1, 0), ("p2-table1", 2, 2)]
    assert tuple(first["x_edges"]) == (34,104,204,269,374)
    assert tuple(first["y_edges"]) == (291,311,331,365,385)
    cells = {(c["row"],c["column"]):c for c in first["cells"]}
    assert len(cells) == 12
    assert cells[0,0]["column_span"] == 4 and cells[0,0]["bounds"] == (34,291,374,311)
    assert cells[2,0]["row_span"] == 2 and cells[2,0]["text"] == "0007"
    assert (3,0) not in cells
    assert cells[2,1]["text"] == "-1.20E-03" and cells[3,1]["text"] == "-0.00"
    assert cells[2,3]["text"] == "line 1\nline 2" and second["cells"][-1]["text"] == ""
    package = core.convert(source, "md")[0]
    with ZipFile(BytesIO(package)) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        recovered = json.loads(archive.read(manifest["table_structure"]))
        from pathlib import Path
        from jsonschema import Draft202012Validator
        schema = Path(__file__).resolve().parents[1] / "docs/schemas/table-structure-1.0.0.json"
        Draft202012Validator(json.loads(schema.read_text())).validate(recovered)
        assert recovered == json.loads(json.dumps(catalog))
        assert archive.read("source.pdf") == source
        assert all(f"assets/page_{p:04d}.png" in archive.namelist() for p in (1,2))


def test_structured_workbook_via_local_endpoint():
    with TestClient(app, headers={"X-Azeo-Token":TOKEN}) as client:
        assert 'value="structured-xlsx"' in client.get("/").text
        doc = client.post("/api/documents", files={"file":("table.pdf", measurement_tables())}).json()["id"]
        try:
            response = client.get(f"/api/documents/{doc}/export/xlsx?mode=structured")
            assert response.status_code == 200
        finally:
            client.delete(f"/api/documents/{doc}")
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ["Sources","Table 1"]
    sheet = workbook["Table 1"]
    assert {str(r) for r in sheet.merged_cells.ranges} == {"A1:D1","A3:A4","A5:D5","A7:A8"}
    assert sheet["A3"].value == "0007" and sheet["B3"].value == "-1.20E-03"
    assert sheet["B7"].value == "+2.500" and sheet["B8"].value == "-0.00"
    assert sheet["C3"].value == "mV" and sheet["D3"].value == "line 1\nline 2"
    assert sheet["D4"].value == "=2+2" and sheet["D4"].data_type == "s"
    assert sheet["D8"].value is None
    assert list(workbook["Sources"].values)[2][:6] == ("Table 1",2,"p2-table1",5,8,2)


@pytest.mark.parametrize("change", ["shifted","changed_header"])
def test_unrelated_tables_kept_on_separate_sheets(change):
    document = core.extract_document(measurement_tables(**{change: True}))
    tables = record(document)["tables"]
    assert [len(t["fragments"]) for t in tables] == [1,1]
    assert "Review separately" in tables[1]["fragments"][0]["review"]


def test_holes_and_overlaps_do_not_become_blank_cells():
    rows = [["A","B"],["C",""]]
    cells = [(0,0,20,10),(10,0,20,10),(0,10,10,20),(10,10,20,20)]
    assert reconstruct(SimpleNamespace(cells=cells), rows, lambda b:b) is None
    assert reconstruct(SimpleNamespace(cells=[(0,0,10,10),*cells[1:3]]), rows, lambda b:b) is None
    with pytest.raises(ValueError, match="losslessly"):
        literal(Workbook().active, 1, 1, "a"*32768)
