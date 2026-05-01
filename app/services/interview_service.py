"""Interview copilot application service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.models import InterviewKitRequest, InterviewKitResponse, RecruiterChatResponse
from app.services.llm_service import llm_service


@dataclass
class InterviewKitRecord:
    """In-memory representation of a generated dossier."""

    request: InterviewKitRequest
    response: InterviewKitResponse


class InterviewService:
    """Coordinates dossier generation and recruiter chat."""

    def __init__(self) -> None:
        self._kits: dict[str, InterviewKitRecord] = {}

    def create_interview_kit(self, request: InterviewKitRequest) -> InterviewKitResponse:
        """Generate and store an interview dossier."""

        response = llm_service.generate_interview_kit(
            candidate_name=request.candidate_name,
            role_title=request.role_title,
            focus_area=request.focus_area,
            resume_text=request.resume_text,
            jd_text=request.jd_text,
        )
        kit_id = str(uuid.uuid4())
        response.kit_id = kit_id
        self._kits[kit_id] = InterviewKitRecord(request=request, response=response)
        return response

    def chat(self, kit_id: str, message: str) -> RecruiterChatResponse:
        """Answer a recruiter question against the stored dossier."""

        record = self._kits.get(kit_id)
        if not record:
            raise KeyError("Interview kit not found.")

        context = self._build_context(record)
        return llm_service.answer_recruiter_question(context=context, recruiter_question=message)

    @staticmethod
    def _build_context(record: InterviewKitRecord) -> str:
        """Flatten dossier content into a reusable text block."""

        response = record.response
        request = record.request
        lines = [
            f"Candidate: {response.candidate_name}",
            f"Role: {response.role_title}",
            f"Focus area: {request.focus_area}",
            f"Fit summary: {response.fit_summary}",
            "Top strengths:",
            *[f"- {item}" for item in response.top_strengths],
            "Risk flags:",
            *[f"- {item}" for item in response.risk_flags],
            "Interviewer strategy:",
            *[f"- {item}" for item in response.interviewer_strategy],
            "Follow-up questions:",
            *[
                f"- [{item.category}] {item.question} | intent: {item.intent}"
                for item in response.follow_up_questions
            ],
            "Scorecard:",
            *[
                f"- {item.dimension}: rating {item.rating}/5 | evidence: {item.evidence} | concern: {item.concern}"
                for item in response.scorecard
            ],
            f"Final recommendation: {response.final_recommendation}",
            "Resume source:",
            request.resume_text,
            "Job description source:",
            request.jd_text,
        ]
        return "\n".join(lines)


interview_service = InterviewService()
