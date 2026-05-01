"""Pydantic models used by the API."""

from typing import Literal

from pydantic import BaseModel, Field


class InterviewKitRequest(BaseModel):
    """Request payload for generating an interview kit."""

    candidate_name: str = Field(..., min_length=1, max_length=80)
    role_title: str = Field(..., min_length=1, max_length=120)
    focus_area: str = Field(default="General screening")
    resume_text: str = Field(..., min_length=20)
    jd_text: str = Field(..., min_length=20)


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


class InterviewKitResponse(BaseModel):
    """Structured output used by the frontend."""

    kit_id: str
    candidate_name: str
    role_title: str
    fit_summary: str
    top_strengths: list[str]
    risk_flags: list[str]
    interviewer_strategy: list[str]
    follow_up_questions: list[InterviewQuestion]
    scorecard: list[ScorecardItem]
    final_recommendation: str


class RecruiterChatRequest(BaseModel):
    """Question asked against an existing interview kit."""

    kit_id: str
    message: str = Field(..., min_length=3, max_length=2000)


class RecruiterChatResponse(BaseModel):
    """Response for recruiter chat."""

    answer: str


class ParseUploadResponse(BaseModel):
    """Text extraction result for a text-based upload."""

    filename: str
    content_type: Literal["text/plain", "text/markdown", "application/octet-stream"]
    text: str


class HealthResponse(BaseModel):
    """Service health response."""

    status: str
    service: str
    version: str
