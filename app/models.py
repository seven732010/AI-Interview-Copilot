"""Pydantic models used by the API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ParseUploadResponse(BaseModel):
    """Text extraction result for a text-based upload."""

    filename: str
    content_type: str
    text: str


class CandidateCreateRequest(BaseModel):
    """Request payload for candidate dossier generation."""

    candidate_name: str = Field(..., min_length=1, max_length=80)
    role_title: str = Field(..., min_length=1, max_length=120)
    focus_area: str = Field(default="综合筛选")
    resume_text: str = Field(..., min_length=20)
    jd_text: str = Field(..., min_length=20)
    recruiter_notes: str = Field(default="")
    generate_dossier: bool = True


class CandidateUpdateRequest(BaseModel):
    """Partial candidate update."""

    role_title: str | None = None
    focus_area: str | None = None
    recruiter_notes: str | None = None


class KnowledgeUploadRequest(BaseModel):
    """Structured knowledge document ingestion request."""

    title: str = Field(..., min_length=1, max_length=120)
    doc_type: Literal["question_bank", "competency_model", "interview_policy", "historical_notes", "playbook"]
    content: str = Field(..., min_length=20)
    source_name: str = Field(default="manual-entry")


class InterviewQuestion(BaseModel):
    """A follow-up interview question."""

    category: str
    question: str
    intent: str


class ScorecardItem(BaseModel):
    """One evaluation dimension."""

    dimension: str
    rating: int = Field(..., ge=1, le=5)
    evidence: str
    concern: str


class EvidenceItem(BaseModel):
    """Retrieved evidence used during analysis or chat."""

    title: str
    snippet: str
    source_type: str


class InterviewDossier(BaseModel):
    """Structured recruiter dossier."""

    candidate_id: str
    fit_summary: str
    top_strengths: list[str]
    risk_flags: list[str]
    interviewer_strategy: list[str]
    follow_up_questions: list[InterviewQuestion]
    scorecard: list[ScorecardItem]
    final_recommendation: str
    evidence: list[EvidenceItem]


class CandidateSummary(BaseModel):
    """Candidate list item."""

    candidate_id: str
    candidate_name: str
    role_title: str
    focus_area: str
    created_at: datetime
    dossier_ready: bool


class CandidateDetail(CandidateSummary):
    """Candidate detail response."""

    resume_text: str
    jd_text: str
    recruiter_notes: str
    dossier: InterviewDossier | None = None


class CandidateListResponse(BaseModel):
    """List candidates response."""

    items: list[CandidateSummary]


class KnowledgeDocumentResponse(BaseModel):
    """Knowledge document metadata."""

    document_id: str
    title: str
    doc_type: str
    source_name: str
    created_at: datetime


class KnowledgeListResponse(BaseModel):
    """List knowledge documents response."""

    items: list[KnowledgeDocumentResponse]


class KnowledgeSearchRequest(BaseModel):
    """Search request against recruitment knowledge base."""

    query: str = Field(..., min_length=3)
    top_k: int = Field(default=4, ge=1, le=10)


class KnowledgeSearchResponse(BaseModel):
    """Knowledge search response."""

    query: str
    results: list[EvidenceItem]


class RecruiterChatRequest(BaseModel):
    """Question asked against an existing candidate dossier."""

    candidate_id: str
    message: str = Field(..., min_length=3, max_length=2000)


class RecruiterChatResponse(BaseModel):
    """Response for recruiter chat."""

    answer: str
    evidence: list[EvidenceItem]


class HealthResponse(BaseModel):
    """Service health response."""

    status: str
    service: str
    version: str


class GenericMessageResponse(BaseModel):
    """Generic success message."""

    message: str
