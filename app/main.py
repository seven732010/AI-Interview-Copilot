"""FastAPI entrypoint for the full AI Interview Copilot application."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import initialize_database
from app.models import (
    CandidateCreateRequest,
    CandidateDetail,
    CandidateListResponse,
    CandidateUpdateRequest,
    GenericMessageResponse,
    HealthResponse,
    KnowledgeListResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeUploadRequest,
    ParseUploadResponse,
    RecruiterChatRequest,
    RecruiterChatResponse,
)
from app.services.interview_service import interview_service

initialize_database()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI Interview Copilot with LangChain, RAG, and recruiter workflows",
)

static_dir = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service=settings.app_name, version=settings.app_version)


@app.post("/api/parse_upload", response_model=ParseUploadResponse)
async def parse_upload(file: UploadFile = File(...)) -> ParseUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空。")
    content = await file.read()
    if len(content) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="文件过大，请控制在 2MB 以内。")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="当前版本仅支持 UTF-8 编码的 txt / md 文件。") from exc
    return ParseUploadResponse(
        filename=file.filename,
        content_type=file.content_type or "application/octet-stream",
        text=text,
    )


@app.post("/api/candidates", response_model=CandidateDetail)
async def create_candidate(request: CandidateCreateRequest) -> CandidateDetail:
    try:
        return interview_service.create_candidate(request)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/candidates", response_model=CandidateListResponse)
async def list_candidates() -> CandidateListResponse:
    return interview_service.list_candidates()


@app.get("/api/candidates/{candidate_id}", response_model=CandidateDetail)
async def get_candidate(candidate_id: str) -> CandidateDetail:
    try:
        return interview_service.get_candidate(candidate_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.patch("/api/candidates/{candidate_id}", response_model=CandidateDetail)
async def update_candidate(candidate_id: str, request: CandidateUpdateRequest) -> CandidateDetail:
    try:
        return interview_service.update_candidate(candidate_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/candidates/{candidate_id}/regenerate", response_model=GenericMessageResponse)
async def regenerate_dossier(candidate_id: str) -> GenericMessageResponse:
    try:
        interview_service.regenerate_dossier(candidate_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return GenericMessageResponse(message="分析包已重新生成。")


@app.post("/api/chat", response_model=RecruiterChatResponse)
async def recruiter_chat(request: RecruiterChatRequest) -> RecruiterChatResponse:
    try:
        return interview_service.recruiter_chat(request.candidate_id, request.message)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/knowledge", response_model=GenericMessageResponse)
async def add_knowledge_document(request: KnowledgeUploadRequest) -> GenericMessageResponse:
    interview_service.add_knowledge_document(request)
    return GenericMessageResponse(message="招聘知识库文档已写入。")


@app.get("/api/knowledge", response_model=KnowledgeListResponse)
async def list_knowledge_documents() -> KnowledgeListResponse:
    return interview_service.list_knowledge_documents()


@app.post("/api/knowledge/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(request: KnowledgeSearchRequest) -> KnowledgeSearchResponse:
    return interview_service.search_knowledge(request.query, request.top_k)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=True)
