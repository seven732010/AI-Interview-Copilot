from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"


def test_parse_upload_text_file() -> None:
    response = client.post(
        "/api/parse_upload",
        files={"file": ("resume.txt", b"Senior Python engineer with FastAPI and hiring loop ownership.", "text/plain")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["filename"] == "resume.txt"
    assert "FastAPI" in payload["text"]


def test_generate_interview_kit_demo_mode() -> None:
    response = client.post(
        "/api/interview_kit",
        json={
            "candidate_name": "Avery Chen",
            "role_title": "Senior Backend Engineer",
            "focus_area": "system design and ownership",
            "resume_text": (
                "Led backend delivery with Python, FastAPI, APIs, and stakeholder communication. "
                "Improved latency by 35% and mentored engineers."
            ),
            "jd_text": (
                "Looking for a senior backend engineer with Python, API design, system design, "
                "ownership, and cloud platform experience."
            ),
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["candidate_name"] == "Avery Chen"
    assert payload["kit_id"]
    assert payload["follow_up_questions"]
    assert payload["scorecard"]


def test_recruiter_chat_after_kit_generation() -> None:
    create_response = client.post(
        "/api/interview_kit",
        json={
            "candidate_name": "Morgan Yu",
            "role_title": "Product Recruiter",
            "focus_area": "stakeholder management",
            "resume_text": (
                "Owned hiring coordination, partnered with leaders, and improved process efficiency "
                "for high-volume recruiting."
            ),
            "jd_text": (
                "Need a recruiter with stakeholder management, process design, and data-driven hiring."
            ),
        },
    )
    kit_id = create_response.json()["kit_id"]

    chat_response = client.post(
        "/api/chat",
        json={"kit_id": kit_id, "message": "What is the biggest hiring risk?"},
    )
    assert chat_response.status_code == 200
    assert "risk" in chat_response.json()["answer"].lower() or "validate" in chat_response.json()["answer"].lower()
