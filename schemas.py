from pydantic import BaseModel
from typing import Optional, List
from enum import Enum

class IntentType(str, Enum):
    GENERATE_PLAN = "generate_plan"
    ANSWER_DOUBT = "answer_doubt"
    GENERATE_MCQ = "generate_mcq"
    EVALUATE_ANSWER = "evaluate_answer"
    RECOMMEND_CONTENT = "recommend_content"

class UserMessage(BaseModel):
    user_id: str
    message: str
    context: Optional[dict] = {}

class PlanRequest(BaseModel):
    user_id: str
    goal: str
    current_level: Optional[str] = "beginner"
    available_hours_per_week: Optional[int] = 10

class MCQRequest(BaseModel):
    user_id: str
    topic: str
    num_questions: Optional[int] = 5
    difficulty: Optional[str] = "medium"

class EvaluateRequest(BaseModel):
    user_id: str
    topic: str
    questions: List[dict]
    answers: List[str]

class ContentRequest(BaseModel):
    user_id: str
    topic: str
    content_type: Optional[str] = "all"  # videos, articles, docs, all

class DoubtRequest(BaseModel):
    user_id: str
    question: str
    topic_context: Optional[str] = ""

class ScoreEntry(BaseModel):
    user_id: str
    topic: str
    score: float
    total: int
    timestamp: Optional[str] = None
