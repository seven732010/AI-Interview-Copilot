"""FastAPI entrypoint."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.models import (
    HealthResponse,
    InterviewKitRequest,
    InterviewKitResponse,
    ParseUploadResponse,
    RecruiterChatRequest,
    RecruiterChatResponse,
)
from app.services.interview_service import interview_service

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI Interview Copilot for recruiters and hiring managers",
)

static_dir = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    """Serve the single-page frontend."""

    return FileResponse(static_dir / "index.html")


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return service metadata."""

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
    )


@app.post("/api/parse_upload", response_model=ParseUploadResponse)
async def parse_upload(file: UploadFile = File(...)) -> ParseUploadResponse:
    """Read simple text uploads for quick recruiter workflows."""

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    content = await file.read()
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File is too large. Keep it under 2MB.")

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400,
            detail="Only UTF-8 text or markdown files are supported in this MVP.",
        ) from exc

    return ParseUploadResponse(
        filename=file.filename,
        content_type=file.content_type or "application/octet-stream",
        text=text,
    )


@app.post("/api/interview_kit", response_model=InterviewKitResponse)
async def create_interview_kit(request: InterviewKitRequest) -> InterviewKitResponse:
    """Generate the recruiter interview dossier."""

    try:
        return interview_service.create_interview_kit(request)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/chat", response_model=RecruiterChatResponse)
async def recruiter_chat(request: RecruiterChatRequest) -> RecruiterChatResponse:
    """Answer follow-up recruiter questions for an existing dossier."""

    try:
        return interview_service.chat(request.kit_id, request.message)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=True)
