from fastapi.testclient import TestClient

import main
import llm_controller


client = TestClient(main.app)


def test_root_healthcheck():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "AI Learning Platform Running"


def test_plan_generate_and_fetch(monkeypatch):
    def fake_generate_roadmap(goal, level, hours):
        return {
            "title": "Backend Engineer Plan",
            "duration_weeks": 4,
            "goal": goal,
            "phases": [],
            "skills_covered": ["python"],
            "prerequisites": [],
        }

    monkeypatch.setattr(llm_controller, "generate_roadmap", fake_generate_roadmap)

    payload = {
        "user_id": "u1",
        "goal": "Backend Engineer",
        "current_level": "beginner",
        "available_hours_per_week": 10,
    }
    create_resp = client.post("/api/plan/generate", json=payload)
    assert create_resp.status_code == 200
    assert create_resp.json()["success"] is True

    fetch_resp = client.get("/api/plan/u1")
    assert fetch_resp.status_code == 200
    assert fetch_resp.json()["success"] is True
    assert fetch_resp.json()["data"]["goal"] == "Backend Engineer"


def test_mcq_evaluate_updates_tracking(monkeypatch):
    def fake_evaluate_answers(topic, questions, answers):
        return {
            "score": 50,
            "correct_count": 1,
            "total": 2,
            "grade": "C",
            "feedback": "Keep practicing",
            "weak_areas": ["joins"],
            "strong_areas": ["select"],
            "question_results": [
                {"id": 1, "correct": True, "explanation": "ok"},
                {"id": 2, "correct": False, "explanation": "review joins"},
            ],
            "recommendations": ["Practice SQL joins"],
        }

    monkeypatch.setattr(llm_controller, "evaluate_answers", fake_evaluate_answers)

    payload = {
        "user_id": "u2",
        "topic": "SQL",
        "questions": [
            {"question": "Q1", "correct_answer": "A", "options": ["A", "B", "C", "D"]},
            {"question": "Q2", "correct_answer": "B", "options": ["A", "B", "C", "D"]},
        ],
        "answers": ["A", "C"],
    }

    resp = client.post("/api/mcq/evaluate", json=payload)
    assert resp.status_code == 200
    assert resp.json()["success"] is True

    dashboard = client.get("/api/tracking/dashboard/u2")
    assert dashboard.status_code == 200
    assert dashboard.json()["success"] is True
    assert dashboard.json()["data"]["total_tests_taken"] == 1
