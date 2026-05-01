"""High-level recruitment workflow service."""

from __future__ import annotations

from langchain_core.documents import Document

from app.models import (
    CandidateCreateRequest,
    CandidateDetail,
    CandidateListResponse,
    CandidateUpdateRequest,
    InterviewDossier,
    KnowledgeListResponse,
    KnowledgeSearchResponse,
    KnowledgeUploadRequest,
    RecruiterChatResponse,
)
from app.repositories import (
    candidate_repository,
    chat_repository,
    dossier_repository,
    knowledge_repository,
)
from app.services.llm_service import llm_service
from app.services.vector_service import vector_service


class InterviewService:
    """Coordinates persistence, retrieval, and recruiter-facing AI workflows."""

    def create_candidate(self, request: CandidateCreateRequest) -> CandidateDetail:
        candidate_id = candidate_repository.create(request)
        self._index_candidate_documents(candidate_id, request)
        if request.generate_dossier:
            dossier = self.regenerate_dossier(candidate_id)
            candidate = candidate_repository.get(candidate_id)
            assert candidate is not None
            candidate.dossier = dossier
            candidate.dossier_ready = True
            return candidate
        candidate = candidate_repository.get(candidate_id)
        assert candidate is not None
        return candidate

    def update_candidate(self, candidate_id: str, request: CandidateUpdateRequest) -> CandidateDetail:
        payload = {
            key: value
            for key, value in request.model_dump().items()
            if value is not None
        }
        candidate_repository.update(candidate_id, payload)
        candidate = candidate_repository.get(candidate_id)
        if candidate is None:
            raise KeyError("Candidate not found.")
        return candidate

    def list_candidates(self) -> CandidateListResponse:
        return CandidateListResponse(items=candidate_repository.list())

    def get_candidate(self, candidate_id: str) -> CandidateDetail:
        candidate = candidate_repository.get(candidate_id)
        if candidate is None:
            raise KeyError("Candidate not found.")
        return candidate

    def regenerate_dossier(self, candidate_id: str) -> InterviewDossier:
        candidate = self.get_candidate(candidate_id)
        candidate_evidence = vector_service.similarity_search(
            f"candidate_{candidate_id}",
            f"{candidate.role_title} {candidate.focus_area}",
            top_k=4,
        )
        knowledge_evidence = vector_service.similarity_search(
            "recruitment_knowledge",
            f"{candidate.role_title} {candidate.focus_area}",
            top_k=4,
        )
        dossier = llm_service.generate_interview_dossier(
            candidate_id=candidate_id,
            candidate_name=candidate.candidate_name,
            role_title=candidate.role_title,
            focus_area=candidate.focus_area,
            resume_text=candidate.resume_text,
            jd_text=candidate.jd_text,
            recruiter_notes=candidate.recruiter_notes,
            candidate_evidence=candidate_evidence,
            knowledge_evidence=knowledge_evidence,
        )
        dossier_repository.upsert(candidate_id, dossier)
        return dossier

    def recruiter_chat(self, candidate_id: str, message: str) -> RecruiterChatResponse:
        candidate = self.get_candidate(candidate_id)
        if candidate.dossier is None:
            candidate.dossier = self.regenerate_dossier(candidate_id)
        candidate_evidence = vector_service.similarity_search(f"candidate_{candidate_id}", message, top_k=4)
        knowledge_evidence = vector_service.similarity_search("recruitment_knowledge", message, top_k=4)
        history = chat_repository.list_recent(candidate_id)
        response = llm_service.answer_recruiter_question(
            candidate=candidate,
            recruiter_question=message,
            history=history,
            candidate_evidence=candidate_evidence,
            knowledge_evidence=knowledge_evidence,
        )
        chat_repository.append(candidate_id, "user", message)
        chat_repository.append(candidate_id, "assistant", response.answer)
        return response

    def add_knowledge_document(self, request: KnowledgeUploadRequest) -> str:
        document_id = knowledge_repository.create(
            title=request.title,
            doc_type=request.doc_type,
            source_name=request.source_name,
            content=request.content,
        )
        vector_service.index_documents(
            "recruitment_knowledge",
            [
                Document(
                    page_content=request.content,
                    metadata={
                        "document_id": document_id,
                        "title": request.title,
                        "source_name": request.source_name,
                        "source_type": request.doc_type,
                    },
                )
            ],
        )
        return document_id

    def list_knowledge_documents(self) -> KnowledgeListResponse:
        return KnowledgeListResponse(items=knowledge_repository.list())

    def search_knowledge(self, query: str, top_k: int) -> KnowledgeSearchResponse:
        results = vector_service.similarity_search("recruitment_knowledge", query, top_k=top_k)
        return KnowledgeSearchResponse(query=query, results=results)

    def _index_candidate_documents(self, candidate_id: str, request: CandidateCreateRequest) -> None:
        documents = [
            Document(
                page_content=request.resume_text,
                metadata={
                    "title": f"{request.candidate_name} 简历",
                    "source_name": "resume",
                    "source_type": "candidate_resume",
                },
            ),
            Document(
                page_content=request.jd_text,
                metadata={
                    "title": f"{request.role_title} JD",
                    "source_name": "job-description",
                    "source_type": "job_description",
                },
            ),
        ]
        if request.recruiter_notes:
            documents.append(
                Document(
                    page_content=request.recruiter_notes,
                    metadata={
                        "title": f"{request.candidate_name} 招聘备注",
                        "source_name": "recruiter-notes",
                        "source_type": "recruiter_notes",
                    },
                )
            )
        vector_service.index_documents(f"candidate_{candidate_id}", documents)


interview_service = InterviewService()
