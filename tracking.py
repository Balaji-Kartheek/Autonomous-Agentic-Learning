"""
Simple in-memory tracking service.
In production, replace with PostgreSQL / MongoDB.
"""
from datetime import datetime
from typing import Dict, List
from collections import defaultdict
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

# In-memory storage
_scores: Dict[str, List[dict]] = defaultdict(list)
_topics_completed: Dict[str, List[str]] = defaultdict(list)
_plans: Dict[str, dict] = {}


class ScoreRequest(BaseModel):
    user_id: str
    topic: str
    score: float
    total: int


class CompleteTopicRequest(BaseModel):
    user_id: str
    topic: str


def save_score(user_id: str, topic: str, score: float, total: int):
    _scores[user_id].append({
        "topic": topic,
        "score": score,
        "total": total,
        "percentage": round((score / total) * 100, 1) if total else 0,
        "timestamp": datetime.utcnow().isoformat()
    })


def save_plan(user_id: str, plan: dict):
    _plans[user_id] = plan


def get_plan(user_id: str) -> dict:
    return _plans.get(user_id, {})


def mark_topic_completed(user_id: str, topic: str):
    if topic not in _topics_completed[user_id]:
        _topics_completed[user_id].append(topic)


def get_dashboard(user_id: str) -> dict:
    scores = _scores.get(user_id, [])
    topics_done = _topics_completed.get(user_id, [])

    # Score trend (last 10)
    recent_scores = scores[-10:]

    # Weak topics: avg score < 60%
    topic_stats: Dict[str, list] = defaultdict(list)
    for s in scores:
        topic_stats[s["topic"]].append(s["percentage"])

    weak_topics = []
    strong_topics = []
    for topic, percs in topic_stats.items():
        avg = sum(percs) / len(percs)
        if avg < 60:
            weak_topics.append({"topic": topic, "avg_score": round(avg, 1)})
        else:
            strong_topics.append({"topic": topic, "avg_score": round(avg, 1)})

    overall_avg = (
        round(sum(s["percentage"] for s in scores) / len(scores), 1)
        if scores else 0
    )

    return {
        "user_id": user_id,
        "total_tests_taken": len(scores),
        "topics_completed": topics_done,
        "overall_avg_score": overall_avg,
        "recent_scores": recent_scores,
        "weak_topics": sorted(weak_topics, key=lambda x: x["avg_score"]),
        "strong_topics": sorted(strong_topics, key=lambda x: x["avg_score"], reverse=True),
        "score_history": scores
    }


@router.get("/dashboard/{user_id}")
async def dashboard(user_id: str):
    return {"success": True, "data": get_dashboard(user_id)}


@router.post("/score")
async def add_score(payload: ScoreRequest):
    save_score(payload.user_id, payload.topic, payload.score, payload.total)
    return {"success": True}


@router.post("/complete-topic")
async def complete_topic(payload: CompleteTopicRequest):
    mark_topic_completed(payload.user_id, payload.topic)
    return {"success": True}
