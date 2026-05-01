"""LangChain-powered dossier generation and recruiter chat with demo fallback."""

from __future__ import annotations

import json
import re
from textwrap import dedent

from openai import OpenAI

from app.config import settings
from app.models import (
    CandidateDetail,
    EvidenceItem,
    InterviewDossier,
    InterviewQuestion,
    RecruiterChatResponse,
    ScorecardItem,
)


class LLMService:
    """Recruitment AI orchestration built on LangChain."""

    def _get_client(self) -> OpenAI:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")
        kwargs = {
            "api_key": settings.openai_api_key,
        }
        if settings.openai_base_url:
            kwargs["base_url"] = settings.openai_base_url
        return OpenAI(**kwargs)

    def generate_interview_dossier(
        self,
        candidate_id: str,
        candidate_name: str,
        role_title: str,
        focus_area: str,
        resume_text: str,
        jd_text: str,
        recruiter_notes: str,
        candidate_evidence: list[EvidenceItem],
        knowledge_evidence: list[EvidenceItem],
    ) -> InterviewDossier:
        """Build a structured recruiter dossier, using LangChain when available."""

        if settings.demo_mode and not settings.openai_api_key:
            return self._generate_demo_dossier(
                candidate_id,
                candidate_name,
                role_title,
                focus_area,
                resume_text,
                jd_text,
                candidate_evidence,
                knowledge_evidence,
            )

        prompt = dedent(
            """
            你是资深招聘分析助手。请根据候选人简历、JD、招聘备注以及检索证据，
            输出结构化的面试分析结果。必须输出 JSON，字段包括：
            fit_summary, top_strengths, risk_flags, interviewer_strategy,
            follow_up_questions, scorecard, final_recommendation。
            其中：
            - top_strengths / risk_flags / interviewer_strategy 为字符串数组
            - follow_up_questions 为对象数组，字段：category, question, intent
            - scorecard 为对象数组，字段：dimension, rating, evidence, concern
            - rating 为 1 到 5 的整数
            不要输出 JSON 之外的内容。

            候选人：{candidate_name}
            岗位：{role_title}
            关注点：{focus_area}

            简历：
            {resume_text}

            JD：
            {jd_text}

            招聘备注：
            {recruiter_notes}

            候选人证据：
            {candidate_evidence}

            招聘知识库证据：
            {knowledge_evidence}
            """
        ).strip()

        try:
            client = self._get_client()
            response = client.responses.create(
                model=settings.openai_model,
                input=prompt.format(
                    candidate_name=candidate_name,
                    role_title=role_title,
                    focus_area=focus_area,
                    resume_text=resume_text,
                    jd_text=jd_text,
                    recruiter_notes=recruiter_notes or "无",
                    candidate_evidence=self._format_evidence(candidate_evidence),
                    knowledge_evidence=self._format_evidence(knowledge_evidence),
                ),
            )
            content = response.output_text
            payload = json.loads(content)
            return InterviewDossier(
                candidate_id=candidate_id,
                fit_summary=payload["fit_summary"],
                top_strengths=payload["top_strengths"],
                risk_flags=payload["risk_flags"],
                interviewer_strategy=payload["interviewer_strategy"],
                follow_up_questions=[InterviewQuestion(**item) for item in payload["follow_up_questions"]],
                scorecard=[ScorecardItem(**item) for item in payload["scorecard"]],
                final_recommendation=payload["final_recommendation"],
                evidence=(candidate_evidence + knowledge_evidence)[:6],
            )
        except Exception:
            if settings.demo_mode:
                return self._generate_demo_dossier(
                    candidate_id,
                    candidate_name,
                    role_title,
                    focus_area,
                    resume_text,
                    jd_text,
                    candidate_evidence,
                    knowledge_evidence,
                )
            raise

    def answer_recruiter_question(
        self,
        candidate: CandidateDetail,
        recruiter_question: str,
        history: list[dict[str, str]],
        candidate_evidence: list[EvidenceItem],
        knowledge_evidence: list[EvidenceItem],
    ) -> RecruiterChatResponse:
        """Answer follow-up recruiter questions with retrieved context."""

        if settings.demo_mode and not settings.openai_api_key:
            return self._demo_chat(candidate, recruiter_question, candidate_evidence, knowledge_evidence)

        prompt = dedent(
            """
            你是招聘负责人副驾驶，只能根据候选人资料、已生成分析包、历史聊天和检索证据回答。
            回答要简洁、专业、可执行，如果信息不足要明确指出缺的证据。

            候选人信息：
            姓名：{candidate_name}
            岗位：{role_title}
            关注点：{focus_area}

            已有分析包：
            {dossier_summary}

            历史对话：
            {history}

            候选人证据：
            {candidate_evidence}

            招聘知识库证据：
            {knowledge_evidence}

            当前问题：
            {recruiter_question}
            """
        ).strip()
        try:
            client = self._get_client()
            response = client.responses.create(
                model=settings.openai_model,
                input=prompt.format(
                    candidate_name=candidate.candidate_name,
                    role_title=candidate.role_title,
                    focus_area=candidate.focus_area,
                    dossier_summary=candidate.dossier.model_dump_json() if candidate.dossier else "无",
                    history=history,
                    candidate_evidence=self._format_evidence(candidate_evidence),
                    knowledge_evidence=self._format_evidence(knowledge_evidence),
                    recruiter_question=recruiter_question,
                ),
            )
            answer = response.output_text
            return RecruiterChatResponse(answer=answer.strip(), evidence=(candidate_evidence + knowledge_evidence)[:6])
        except Exception:
            if settings.demo_mode:
                return self._demo_chat(candidate, recruiter_question, candidate_evidence, knowledge_evidence)
            raise

    def _generate_demo_dossier(
        self,
        candidate_id: str,
        candidate_name: str,
        role_title: str,
        focus_area: str,
        resume_text: str,
        jd_text: str,
        candidate_evidence: list[EvidenceItem],
        knowledge_evidence: list[EvidenceItem],
    ) -> InterviewDossier:
        resume_keywords = self._extract_keywords(resume_text)
        jd_keywords = self._extract_keywords(jd_text)
        overlap = [word for word in resume_keywords if word in jd_keywords][:6]
        missing = [word for word in jd_keywords if word not in resume_keywords][:5]
        evidence = (candidate_evidence + knowledge_evidence)[:6]

        return InterviewDossier(
            candidate_id=candidate_id,
            fit_summary=(
                f"{candidate_name} 与 {role_title} 的匹配度整体偏高，简历在 "
                f"{'、'.join(overlap[:3]) if overlap else '通用执行能力'} 上有明显信号，"
                f"建议围绕 {missing[0] if missing else focus_area} 做重点验证。"
            ),
            top_strengths=[
                f"简历与 JD 在 {'、'.join(overlap[:3]) if overlap else '核心职责'} 上存在直接重合。",
                "具备可量化成果或项目影响描述，便于面试中继续追问业务结果。",
                "候选人资料中有一定 ownership / 沟通 / 推进信号，可用于行为面试验证。",
            ],
            risk_flags=[
                f"JD 中关于 {'、'.join(missing[:3]) if missing else '复杂场景深度'} 的证据不够直接。",
                "需要确认候选人是否真正主导过关键决策，而不只是参与执行。",
            ],
            interviewer_strategy=[
                f"先从 {focus_area} 切入，让候选人讲一个最复杂的代表项目。",
                "随后围绕一项量化结果追问候选人的具体贡献、权衡和复盘。",
                f"针对 {missing[0] if missing else '潜在能力缺口'} 准备场景化追问。",
            ],
            follow_up_questions=[
                InterviewQuestion(
                    category="项目深挖",
                    question=f"请详细讲一个最能体现你在 {overlap[0] if overlap else role_title} 上能力的项目。",
                    intent="验证候选人是深度参与还是浅层接触。",
                ),
                InterviewQuestion(
                    category="能力缺口验证",
                    question=f"JD 比较强调 {missing[0] if missing else focus_area}，你过去如何覆盖这类能力？",
                    intent="验证候选人能否弥补资料中的空白证据。",
                ),
                InterviewQuestion(
                    category="结果导向",
                    question="你最有代表性的量化成果是什么？其中你起了什么决定性作用？",
                    intent="判断候选人是否真正带来了结果，而不仅仅是参与流程。",
                ),
                InterviewQuestion(
                    category="协作沟通",
                    question="讲一次你和业务或跨团队存在分歧，最终如何达成一致的经历。",
                    intent="验证沟通、推进和影响力。",
                ),
            ],
            scorecard=[
                ScorecardItem(
                    dimension="岗位匹配度",
                    rating=4 if overlap else 3,
                    evidence=f"候选人资料与岗位在 {'、'.join(overlap[:3]) if overlap else '通用能力'} 上存在对齐。",
                    concern=f"缺少对 {missing[0]} 的直接证据。" if missing else "仍需通过面试验证真实深度。",
                ),
                ScorecardItem(
                    dimension="专业深度",
                    rating=4 if len(overlap) >= 2 else 3,
                    evidence="简历已体现一定项目复杂度和执行经验。",
                    concern="需要在系统设计、复杂决策或关键难点上继续追问。",
                ),
                ScorecardItem(
                    dimension="沟通与协作",
                    rating=3,
                    evidence="资料中可观察到一定跨团队或推进信号。",
                    concern="还需现场验证表达清晰度和 stakeholder management 能力。",
                ),
            ],
            final_recommendation="建议进入正式面试，并针对能力空白和项目真实性做重点验证。",
            evidence=evidence,
        )

    def _demo_chat(
        self,
        candidate: CandidateDetail,
        recruiter_question: str,
        candidate_evidence: list[EvidenceItem],
        knowledge_evidence: list[EvidenceItem],
    ) -> RecruiterChatResponse:
        risk = candidate.dossier.risk_flags[0] if candidate.dossier and candidate.dossier.risk_flags else "候选人资料中的关键缺口"
        answer = (
            f"针对你的问题“{recruiter_question}”，我建议优先围绕“{risk}”展开追问。"
            f" 当前候选人的正向信号主要集中在 {candidate.role_title} 相关经历，"
            f" 但仍需验证项目深度、真实 ownership 以及结果是否可复用到目标岗位。"
        )
        return RecruiterChatResponse(answer=answer, evidence=(candidate_evidence + knowledge_evidence)[:6])

    @staticmethod
    def _format_evidence(items: list[EvidenceItem]) -> str:
        if not items:
            return "无"
        return "\n".join(
            f"- [{item.source_type}] {item.title}: {item.snippet}"
            for item in items
        )

    @staticmethod
    def _extract_keywords(text: str) -> list[str]:
        lowered = text.lower()
        normalized = re.sub(r"[^a-z0-9+#/. \u4e00-\u9fff]+", " ", lowered)
        stop_words = {
            "with", "from", "that", "this", "have", "has", "been", "were", "will",
            "about", "their", "them", "into", "across", "under", "more", "than", "using",
            "build", "built", "help", "work", "worked", "team", "teams", "role", "years",
            "and", "for", "the", "are", "our", "you", "looking", "need", "needs", "senior",
            "engineer", "engineers", "what", "who", "负责", "参与", "相关", "具备", "能够",
        }
        tokens: list[str] = []
        for word in normalized.split():
            if len(word) < 2 or word in stop_words:
                continue
            if word not in tokens:
                tokens.append(word)
        return tokens[:24]


llm_service = LLMService()
