import base64
import os
import shutil
import tempfile
import traceback
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from engine import run

BASE = Path(__file__).resolve().parent

# Vercel's application directory is read-only. Use /tmp when deployed.
# Locally, use the project's runtime directory.
IS_VERCEL = os.environ.get("VERCEL") == "1"
DEFAULT_DATA_DIR = "/tmp/case2-runtime" if IS_VERCEL else str(BASE / "runtime")
DATA = Path(os.environ.get("DATA_DIR", DEFAULT_DATA_DIR))
DATA.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 50 * 1024 * 1024

app = FastAPI()
templates = Jinja2Templates(directory=str(BASE / "templates"))


def render_home(request: Request, *, error=None, results=None, download_data=None):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "error": error,
            "results": results,
            "download_data": download_data,
        },
    )


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    # No job history is stored or displayed. Each visit starts a fresh session.
    return render_home(request)


async def save_upload(upload: UploadFile, destination: Path, expected_suffix: str):
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix != expected_suffix:
        raise ValueError(
            f"{upload.filename or 'Uploaded file'}: expected a {expected_suffix} file"
        )

    total = 0
    with destination.open("wb") as output:
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break

            total += len(chunk)
            if total > MAX_FILE_SIZE:
                raise ValueError(f"{upload.filename}: file exceeds 50 MB")

            output.write(chunk)

    if total == 0:
        raise ValueError(f"{upload.filename}: file is empty")


@app.post("/upload", response_class=HTMLResponse)
async def upload(
    request: Request,
    wage: UploadFile = File(...),
    pf: UploadFile = File(...),
    esic: UploadFile = File(...),
):
    # One request handles one upload, runs reconciliation, and returns its
    # results directly. No SQLite, saved-job list, or background job is used.
    try:
        with tempfile.TemporaryDirectory(
            prefix="case2-current-",
            dir=str(DATA),
        ) as temp_dir:
            folder = Path(temp_dir)

            await save_upload(wage, folder / "wage.xlsx", ".xlsx")
            await save_upload(pf, folder / "pf.pdf", ".pdf")
            await save_upload(esic, folder / "esic.pdf", ".pdf")

            params = {
                "wage": "wage.xlsx",
                "pf": "pf.pdf",
                "esic": "esic.pdf",
            }

            results = run(folder, params)
            report_path = folder / "report.xlsx"

            if not report_path.exists():
                raise RuntimeError("The reconciliation completed but no Excel report was generated.")

            # The report is embedded in this response so the download does not
            # depend on a later request reaching the same serverless instance.
            report_bytes = report_path.read_bytes()
            encoded_report = base64.b64encode(report_bytes).decode("ascii")
            download_data = (
                "data:application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet;base64," + encoded_report
            )

            return render_home(
                request,
                results=results,
                download_data=download_data,
            )

    except ValueError as exc:
        return render_home(request, error=str(exc))

    except Exception as exc:
        traceback.print_exc()
        return render_home(
            request,
            error=f"Processing failed: {str(exc)[:500]}",
        )

    finally:
        await wage.close()
        await pf.close()
        await esic.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
