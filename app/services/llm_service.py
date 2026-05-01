"""OpenAI-powered structured generation helpers with a local demo fallback."""

from __future__ import annotations

import json
import re
from textwrap import dedent

from openai import OpenAI

from app.config import settings
from app.models import (
    InterviewKitResponse,
    InterviewQuestion,
    RecruiterChatResponse,
    ScorecardItem,
)


class LLMService:
    """Thin wrapper around the OpenAI Responses API."""

    def __init__(self) -> None:
        self._client: OpenAI | None = None

    def _get_client(self) -> OpenAI:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")
        if self._client is None:
            kwargs = {"api_key": settings.openai_api_key}
            if settings.openai_base_url:
                kwargs["base_url"] = settings.openai_base_url
            self._client = OpenAI(**kwargs)
        return self._client

    def generate_interview_kit(
        self,
        candidate_name: str,
        role_title: str,
        focus_area: str,
        resume_text: str,
        jd_text: str,
    ) -> InterviewKitResponse:
        """Generate a structured recruiter briefing package."""
        if settings.demo_mode and not settings.openai_api_key:
            return self._generate_demo_interview_kit(
                candidate_name=candidate_name,
                role_title=role_title,
                focus_area=focus_area,
                resume_text=resume_text,
                jd_text=jd_text,
            )

        schema = {
            "type": "object",
            "properties": {
                "fit_summary": {"type": "string"},
                "top_strengths": {"type": "array", "items": {"type": "string"}},
                "risk_flags": {"type": "array", "items": {"type": "string"}},
                "interviewer_strategy": {"type": "array", "items": {"type": "string"}},
                "follow_up_questions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "category": {"type": "string"},
                            "question": {"type": "string"},
                            "intent": {"type": "string"},
                        },
                        "required": ["category", "question", "intent"],
                        "additionalProperties": False,
                    },
                },
                "scorecard": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "dimension": {"type": "string"},
                            "rating": {"type": "integer"},
                            "evidence": {"type": "string"},
                            "concern": {"type": "string"},
                        },
                        "required": ["dimension", "rating", "evidence", "concern"],
                        "additionalProperties": False,
                    },
                },
                "final_recommendation": {"type": "string"},
            },
            "required": [
                "fit_summary",
                "top_strengths",
                "risk_flags",
                "interviewer_strategy",
                "follow_up_questions",
                "scorecard",
                "final_recommendation",
            ],
            "additionalProperties": False,
        }

        prompt = dedent(
            f"""
            You are an elite recruiting analyst helping a hiring manager prepare for an interview.

            Candidate name: {candidate_name}
            Role title: {role_title}
            Focus area: {focus_area}

            Resume:
            {resume_text}

            Job description:
            {jd_text}

            Produce a concise but high-signal recruiter briefing. Be evidence-based, do not invent facts,
            and call out missing evidence explicitly inside the concerns or risk flags when needed.
            """
        ).strip()

        try:
            client = self._get_client()
            response = client.responses.create(
                model=settings.openai_model,
                input=prompt,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "interview_kit",
                        "schema": schema,
                        "strict": True,
                    }
                },
            )

            content = response.output_text
            parsed = json.loads(content)
            return InterviewKitResponse(
                kit_id="",
                candidate_name=candidate_name,
                role_title=role_title,
                **parsed,
            )
        except Exception:
            if settings.demo_mode:
                return self._generate_demo_interview_kit(
                    candidate_name=candidate_name,
                    role_title=role_title,
                    focus_area=focus_area,
                    resume_text=resume_text,
                    jd_text=jd_text,
                )
            raise

    def answer_recruiter_question(
        self,
        context: str,
        recruiter_question: str,
    ) -> RecruiterChatResponse:
        """Answer follow-up recruiter questions using generated context."""
        if settings.demo_mode and not settings.openai_api_key:
            return self._answer_demo_question(context=context, recruiter_question=recruiter_question)

        prompt = dedent(
            f"""
            You are a recruiter copilot. Answer only from the provided interview dossier.
            If the answer is uncertain, say what evidence is missing and suggest one follow-up question.

            Interview dossier:
            {context}

            Recruiter question:
            {recruiter_question}
            """
        ).strip()

        try:
            client = self._get_client()
            response = client.responses.create(
                model=settings.openai_model,
                input=prompt,
            )
            return RecruiterChatResponse(answer=response.output_text.strip())
        except Exception:
            if settings.demo_mode:
                return self._answer_demo_question(context=context, recruiter_question=recruiter_question)
            raise

    def _generate_demo_interview_kit(
        self,
        candidate_name: str,
        role_title: str,
        focus_area: str,
        resume_text: str,
        jd_text: str,
    ) -> InterviewKitResponse:
        """Generate a deterministic dossier when no remote model is configured."""

        resume_keywords = self._extract_keywords(resume_text)
        jd_keywords = self._extract_keywords(jd_text)
        overlap = [word for word in resume_keywords if word in jd_keywords][:5]
        missing = [word for word in jd_keywords if word not in resume_keywords][:5]

        strengths = self._build_strengths(resume_text, overlap)
        risks = self._build_risks(resume_text, missing)
        strategy = self._build_strategy(focus_area, overlap, missing)
        questions = self._build_questions(role_title, focus_area, overlap, missing)
        scorecard = self._build_scorecard(overlap, missing, resume_text)

        summary = (
            f"{candidate_name} shows relevant evidence for {role_title}, especially around "
            f"{', '.join(overlap[:3]) if overlap else 'core execution and transferable experience'}. "
            f"The main validation work should focus on {missing[0] if missing else 'depth, ownership, and decision-making'}."
        )
        recommendation = (
            "Advance to interview with targeted validation on missing competencies."
            if len(overlap) >= 2
            else "Borderline fit. Use the interview to validate role depth before advancing."
        )

        return InterviewKitResponse(
            kit_id="",
            candidate_name=candidate_name,
            role_title=role_title,
            fit_summary=summary,
            top_strengths=strengths,
            risk_flags=risks,
            interviewer_strategy=strategy,
            follow_up_questions=questions,
            scorecard=scorecard,
            final_recommendation=recommendation,
        )

    def _answer_demo_question(self, context: str, recruiter_question: str) -> RecruiterChatResponse:
        """Return a grounded local answer in demo mode."""

        lines = context.splitlines()
        top_strengths = [line[2:] for line in lines if line.startswith("- ")][:4]
        answer = (
            f"Based on the dossier, the strongest signals are {', '.join(top_strengths[:3])}. "
            f"For your question '{recruiter_question}', I would validate the candidate with one focused follow-up "
            f"on ownership, one on measurable impact, and one on any skill gap noted in the risk flags."
        )
        return RecruiterChatResponse(answer=answer)

    @staticmethod
    def _extract_keywords(text: str) -> list[str]:
        """Extract simple keywords for the deterministic demo mode."""

        lowered = text.lower()
        normalized = re.sub(r"[^a-z0-9+#/. ]+", " ", lowered)
        stop_words = {
            "with", "from", "that", "this", "have", "has", "been", "were", "will", "your",
            "about", "their", "them", "into", "across", "under", "more", "than", "using",
            "build", "built", "help", "work", "worked", "team", "teams", "role", "years",
            "and", "for", "the", "are", "our", "you", "looking", "need", "needs", "senior",
            "engineer", "engineers", "what", "youll", "will", "who", "into", "across",
        }
        tokens: list[str] = []
        for word in normalized.split():
            if len(word) < 3 or word in stop_words:
                continue
            if word not in tokens:
                tokens.append(word)
        return tokens[:20]

    @staticmethod
    def _build_strengths(resume_text: str, overlap: list[str]) -> list[str]:
        strengths = []
        if overlap:
            strengths.append(f"Resume overlaps with the role on {', '.join(overlap[:3])}.")
        if any(word in resume_text.lower() for word in ["led", "owner", "owned", "mentored"]):
            strengths.append("Shows signals of ownership or leadership in past work.")
        if any(word in resume_text.lower() for word in ["improved", "reduced", "%", "increased"]):
            strengths.append("Includes measurable impact rather than only task descriptions.")
        if any(word in resume_text.lower() for word in ["python", "fastapi", "api", "backend"]):
            strengths.append("Technical stack appears relevant to modern backend workflows.")
        return strengths[:4] or ["Has some transferable experience that maps to the role."]

    @staticmethod
    def _build_risks(resume_text: str, missing: list[str]) -> list[str]:
        risks = []
        if missing:
            risks.append(f"Missing explicit evidence for {', '.join(missing[:3])}.")
        if not any(char.isdigit() for char in resume_text):
            risks.append("Resume has limited quantified results, so impact needs validation.")
        if "senior" in resume_text.lower() or "lead" in resume_text.lower():
            risks.append("Leadership scope is mentioned but the concrete team or project scope is unclear.")
        return risks[:4] or ["Resume is promising, but depth should be validated live."]

    @staticmethod
    def _build_strategy(focus_area: str, overlap: list[str], missing: list[str]) -> list[str]:
        strategy = [
            f"Start with a 5-minute walkthrough focused on {focus_area.lower()}.",
            "Use one behavioral question to test ownership, tradeoffs, and communication.",
        ]
        if overlap:
            strategy.append(f"Probe depth on claimed strengths such as {', '.join(overlap[:2])}.")
        if missing:
            strategy.append(f"Validate the gap around {missing[0]} with a concrete scenario question.")
        return strategy[:4]

    @staticmethod
    def _build_questions(
        role_title: str,
        focus_area: str,
        overlap: list[str],
        missing: list[str],
    ) -> list[InterviewQuestion]:
        primary_overlap = overlap[0] if overlap else "relevant domain work"
        primary_gap = missing[0] if missing else "a potentially missing competency"
        return [
            InterviewQuestion(
                category="Depth",
                question=f"Walk me through the hardest project where you used {primary_overlap}.",
                intent="Validate whether the experience is hands-on or only surface level.",
            ),
            InterviewQuestion(
                category="Gap Validation",
                question=f"I don't see clear evidence for {primary_gap}. How have you handled adjacent work?",
                intent="Test whether the candidate can close an apparent skill gap.",
            ),
            InterviewQuestion(
                category="Decision Making",
                question=f"For a {role_title} role, tell me about a tradeoff-heavy decision tied to {focus_area}.",
                intent="Check judgment, communication, and prioritization.",
            ),
            InterviewQuestion(
                category="Impact",
                question="What measurable outcome are you most proud of, and how did you influence it?",
                intent="Separate activity from real business or engineering impact.",
            ),
        ]

    @staticmethod
    def _build_scorecard(overlap: list[str], missing: list[str], resume_text: str) -> list[ScorecardItem]:
        communication_rating = 4 if any(word in resume_text.lower() for word in ["presented", "partnered", "stakeholder"]) else 3
        return [
            ScorecardItem(
                dimension="Role Relevance",
                rating=4 if overlap else 3,
                evidence=f"Resume shares signals with the JD around {', '.join(overlap[:3]) or 'transferable skills'}.",
                concern=f"Need live validation for {missing[0]}." if missing else "Need deeper examples beyond the resume summary.",
            ),
            ScorecardItem(
                dimension="Technical Depth",
                rating=4 if len(overlap) >= 2 else 3,
                evidence="Candidate lists technologies and experience that partially map to the target role.",
                concern="Need project-level detail on architecture, tradeoffs, and execution ownership.",
            ),
            ScorecardItem(
                dimension="Communication",
                rating=communication_rating,
                evidence="Resume has enough context to infer some cross-functional or storytelling ability.",
                concern="Interview should confirm clarity, brevity, and stakeholder alignment.",
            ),
        ]


llm_service = LLMService()
