from fastapi.testclient import TestClient
import app as module


def fake_run(folder, params):
    # Simulate the reconciliation engine without depending on sample files.
    (folder / "report.xlsx").write_bytes(b"test-excel-report")
    return {
        "Summary": [{"Status": "Matched", "PF": 1, "ESIC": 1}],
        "Employee verification": [{"Employee": "Test Employee", "PF status": "Matched", "ESIC status": "Matched"}],
        "Exceptions": [],
        "Source evidence": [],
        "Validation": [],
    }


def test_home_has_no_saved_jobs():
    with TestClient(module.app) as client:
        response = client.get("/")
        assert response.status_code == 200
        assert "Saved jobs" not in response.text
        assert "New analysis" in response.text


def test_upload_returns_current_results_and_excel(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "DATA", tmp_path)
    monkeypatch.setattr(module, "run", fake_run)

    files = {
        "wage": ("wages.xlsx", b"excel-content", "application/octet-stream"),
        "pf": ("pf.pdf", b"pf-content", "application/pdf"),
        "esic": ("esic.pdf", b"esic-content", "application/pdf"),
    }

    with TestClient(module.app) as client:
        response = client.post("/upload", files=files)

    assert response.status_code == 200
    assert "Current job results" in response.text
    assert "Download Excel report" in response.text
    assert "Saved jobs" not in response.text
    assert "Test Employee" in response.text


def test_invalid_extension_shows_error():
    files = {
        "wage": ("wages.csv", b"not an excel file", "text/csv"),
        "pf": ("pf.pdf", b"fake pdf", "application/pdf"),
        "esic": ("esic.pdf", b"fake pdf", "application/pdf"),
    }

    with TestClient(module.app) as client:
        response = client.post("/upload", files=files)

    assert response.status_code == 200
    assert "expected a .xlsx file" in response.text
