from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.schemas import ErrorResponse, HealthResponse, ReportRecord, TranscriptCreateRequest
from app.services.storage import ensure_data_dirs, load_report
from app.services.workflow import WorkflowError, create_report_from_audio, create_report_from_transcript


settings = get_settings()
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title=settings.app_name)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.on_event("startup")
async def startup_event() -> None:
    ensure_data_dirs()


@app.exception_handler(WorkflowError)
async def workflow_error_handler(_: Request, exc: WorkflowError) -> JSONResponse:
    return JSONResponse(status_code=400, content=ErrorResponse(detail=str(exc)).model_dump())


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/manifest.webmanifest", include_in_schema=False)
async def manifest() -> FileResponse:
    return FileResponse(STATIC_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
async def service_worker() -> FileResponse:
    return FileResponse(STATIC_DIR / "sw.js", media_type="application/javascript")


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(mock_ai=settings.enable_mock_ai)


@app.get("/api/reports/{report_id}", response_model=ReportRecord)
async def get_report(report_id: str) -> ReportRecord:
    report_path = settings.report_dir / f"{report_id}.json"
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="日報が見つかりません。")
    return load_report(report_id)


@app.post("/api/reports", response_model=ReportRecord)
async def create_report(audio: UploadFile = File(...)) -> ReportRecord:
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="音声ファイルが空です。")
    return await create_report_from_audio(
        original_filename=audio.filename or "recording.webm",
        content_type=audio.content_type,
        audio_bytes=audio_bytes,
    )


@app.post("/api/reports/from-text", response_model=ReportRecord)
async def create_report_from_text(body: TranscriptCreateRequest) -> ReportRecord:
    return await create_report_from_transcript(body.transcript)
