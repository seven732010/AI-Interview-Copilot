"""Persistence layer for candidates, dossiers, chat history, and knowledge docs."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from app.database import get_connection
from app.models import (
    CandidateCreateRequest,
    CandidateDetail,
    CandidateSummary,
    InterviewDossier,
    KnowledgeDocumentResponse,
)


def utc_now() -> str:
    """Return ISO-formatted UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


class CandidateRepository:
    """SQLite access for candidate records."""

    def create(self, request: CandidateCreateRequest) -> str:
        candidate_id = str(uuid.uuid4())
        now = utc_now()
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO candidates (
                    candidate_id, candidate_name, role_title, focus_area,
                    resume_text, jd_text, recruiter_notes, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    candidate_id,
                    request.candidate_name,
                    request.role_title,
                    request.focus_area,
                    request.resume_text,
                    request.jd_text,
                    request.recruiter_notes,
                    now,
                    now,
                ),
            )
        return candidate_id

    def update(self, candidate_id: str, payload: dict[str, str]) -> None:
        if not payload:
            return
        assignments = ", ".join(f"{field} = ?" for field in payload.keys())
        values = list(payload.values()) + [utc_now(), candidate_id]
        with get_connection() as conn:
            conn.execute(
                f"UPDATE candidates SET {assignments}, updated_at = ? WHERE candidate_id = ?",
                values,
            )

    def list(self) -> list[CandidateSummary]:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT c.*, d.candidate_id AS dossier_candidate
                FROM candidates c
                LEFT JOIN dossiers d ON d.candidate_id = c.candidate_id
                ORDER BY c.created_at DESC
                """
            ).fetchall()
        return [
            CandidateSummary(
                candidate_id=row["candidate_id"],
                candidate_name=row["candidate_name"],
                role_title=row["role_title"],
                focus_area=row["focus_area"],
                created_at=datetime.fromisoformat(row["created_at"]),
                dossier_ready=bool(row["dossier_candidate"]),
            )
            for row in rows
        ]

    def get(self, candidate_id: str) -> CandidateDetail | None:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT c.*, d.payload_json AS dossier_json
                FROM candidates c
                LEFT JOIN dossiers d ON d.candidate_id = c.candidate_id
                WHERE c.candidate_id = ?
                """,
                (candidate_id,),
            ).fetchone()
        if row is None:
            return None
        dossier = InterviewDossier(**json.loads(row["dossier_json"])) if row["dossier_json"] else None
        return CandidateDetail(
            candidate_id=row["candidate_id"],
            candidate_name=row["candidate_name"],
            role_title=row["role_title"],
            focus_area=row["focus_area"],
            created_at=datetime.fromisoformat(row["created_at"]),
            dossier_ready=dossier is not None,
            resume_text=row["resume_text"],
            jd_text=row["jd_text"],
            recruiter_notes=row["recruiter_notes"],
            dossier=dossier,
        )


class DossierRepository:
    """SQLite access for generated dossiers."""

    def upsert(self, candidate_id: str, dossier: InterviewDossier) -> None:
        now = utc_now()
        payload_json = dossier.model_dump_json()
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO dossiers (candidate_id, payload_json, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(candidate_id) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (candidate_id, payload_json, now, now),
            )


class ChatRepository:
    """SQLite access for recruiter chat history."""

    def append(self, candidate_id: str, role: str, message: str) -> None:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO chat_messages (message_id, candidate_id, role, message, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), candidate_id, role, message, utc_now()),
            )

    def list_recent(self, candidate_id: str, limit: int = 8) -> list[dict[str, str]]:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT role, message
                FROM chat_messages
                WHERE candidate_id = ?
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (candidate_id, limit),
            ).fetchall()
        return [{"role": row["role"], "message": row["message"]} for row in reversed(rows)]


class KnowledgeRepository:
    """SQLite access for recruitment knowledge documents."""

    def create(self, title: str, doc_type: str, source_name: str, content: str) -> str:
        document_id = str(uuid.uuid4())
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO knowledge_documents (document_id, title, doc_type, source_name, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (document_id, title, doc_type, source_name, content, utc_now()),
            )
        return document_id

    def list(self) -> list[KnowledgeDocumentResponse]:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT document_id, title, doc_type, source_name, created_at
                FROM knowledge_documents
                ORDER BY created_at DESC
                """
            ).fetchall()
        return [
            KnowledgeDocumentResponse(
                document_id=row["document_id"],
                title=row["title"],
                doc_type=row["doc_type"],
                source_name=row["source_name"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )
            for row in rows
        ]


candidate_repository = CandidateRepository()
dossier_repository = DossierRepository()
chat_repository = ChatRepository()
knowledge_repository = KnowledgeRepository()
