from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_candidate() -> str:
    response = client.post(
        "/api/candidates",
        json={
            "candidate_name": "Avery Chen",
            "role_title": "Senior Backend Engineer",
            "focus_area": "系统设计与 owner 意识",
            "resume_text": (
                "Led backend delivery with Python, FastAPI, APIs, and stakeholder communication. "
                "Improved latency by 35% and mentored engineers."
            ),
            "jd_text": (
                "Looking for a senior backend engineer with Python, API design, system design, "
                "ownership, and cloud platform experience."
            ),
            "recruiter_notes": "团队关注候选人是否具备系统设计深度和跨团队影响力。",
            "generate_dossier": True,
        },
    )
    assert response.status_code == 200
    return response.json()["candidate_id"]


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_parse_upload_text_file() -> None:
    response = client.post(
        "/api/parse_upload",
        files={"file": ("resume.txt", b"Senior Python engineer with FastAPI and hiring loop ownership.", "text/plain")},
    )
    assert response.status_code == 200
    assert "FastAPI" in response.json()["text"]


def test_candidate_creation_and_fetch() -> None:
    candidate_id = create_candidate()
    response = client.get(f"/api/candidates/{candidate_id}")
    assert response.status_code == 200
    payload = response.json()
    assert payload["candidate_name"] == "Avery Chen"
    assert payload["dossier"]["follow_up_questions"]
    assert payload["dossier"]["evidence"] == [] or isinstance(payload["dossier"]["evidence"], list)


def test_knowledge_upload_search_and_chat() -> None:
    knowledge_response = client.post(
        "/api/knowledge",
        json={
            "title": "后端岗位面试题模板",
            "doc_type": "question_bank",
            "content": "重点评估系统设计、owner 意识、跨团队推进、性能优化和故障复盘能力。",
            "source_name": "talent-team",
        },
    )
    assert knowledge_response.status_code == 200

    search_response = client.post(
        "/api/knowledge/search",
        json={"query": "如何判断候选人的 owner 意识？", "top_k": 3},
    )
    assert search_response.status_code == 200
    assert search_response.json()["results"]

    candidate_id = create_candidate()
    chat_response = client.post(
        "/api/chat",
        json={"candidate_id": candidate_id, "message": "这个候选人最大的 hiring risk 是什么？"},
    )
    assert chat_response.status_code == 200
    payload = chat_response.json()
    assert payload["answer"]
    assert isinstance(payload["evidence"], list)
