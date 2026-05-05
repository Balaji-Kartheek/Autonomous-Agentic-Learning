import google.generativeai as genai
import json
import re
from typing import Optional
from config import GEMINI_API_KEY

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-2.0-flash")

ORCHESTRATOR_SYSTEM = """You are an AI learning assistant orchestrator. 
Analyze user messages and determine the intent. Respond ONLY with valid JSON.
Intents: generate_plan, answer_doubt, generate_mcq, evaluate_answer, recommend_content

Response format: {"intent": "<intent>", "entities": {"topic": "...", "goal": "...", "difficulty": "..."}}"""

def detect_intent(message: str) -> dict:
    """Detect user intent from message"""
    prompt = f"""{ORCHESTRATOR_SYSTEM}

User message: "{message}"

Return JSON only."""
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        # Strip markdown code blocks if present
        text = re.sub(r"```(?:json)?\n?", "", text).strip()
        return json.loads(text)
    except Exception:
        return {"intent": "answer_doubt", "entities": {"topic": message}}


def generate_roadmap(goal: str, level: str, hours_per_week: int) -> dict:
    """Generate a weekly learning roadmap"""
    prompt = f"""Create a detailed learning roadmap for someone who wants to become a {goal}.
Current level: {level}
Available time: {hours_per_week} hours/week

Return ONLY valid JSON in this exact format:
{{
  "title": "Roadmap title",
  "duration_weeks": <number>,
  "goal": "{goal}",
  "phases": [
    {{
      "phase": 1,
      "name": "Phase name",
      "weeks": "Week 1-N",
      "topics": ["topic1", "topic2"],
      "weekly_plan": [
        {{"week": 1, "focus": "topic", "tasks": ["task1", "task2"], "hours": <number>}}
      ]
    }}
  ],
  "skills_covered": ["skill1", "skill2"],
  "prerequisites": ["prereq1"]
}}"""
    response = model.generate_content(prompt)
    text = response.text.strip()
    text = re.sub(r"```(?:json)?\n?", "", text).strip()
    return json.loads(text)


def answer_doubt(question: str, topic_context: str = "") -> dict:
    """Answer a user's learning doubt"""
    context = f"Topic context: {topic_context}\n" if topic_context else ""
    prompt = f"""{context}You are an expert tutor. Answer this learning question clearly and concisely.
Make your answer structured with explanation, example, and a key takeaway.

Question: {question}

Return ONLY valid JSON:
{{
  "answer": "detailed explanation",
  "example": "code or practical example if applicable",
  "key_takeaway": "one sentence summary",
  "related_topics": ["topic1", "topic2"],
  "difficulty_level": "beginner/intermediate/advanced"
}}"""
    response = model.generate_content(prompt)
    text = response.text.strip()
    text = re.sub(r"```(?:json)?\n?", "", text).strip()
    return json.loads(text)


def generate_mcq(topic: str, num_questions: int = 5, difficulty: str = "medium") -> dict:
    """Generate MCQ questions for a topic"""
    prompt = f"""Generate {num_questions} multiple choice questions about "{topic}" at {difficulty} difficulty.

Return ONLY valid JSON:
{{
  "topic": "{topic}",
  "difficulty": "{difficulty}",
  "questions": [
    {{
      "id": 1,
      "question": "Question text?",
      "options": ["A) option1", "B) option2", "C) option3", "D) option4"],
      "correct_answer": "A",
      "explanation": "Why this is correct"
    }}
  ]
}}"""
    response = model.generate_content(prompt)
    text = response.text.strip()
    text = re.sub(r"```(?:json)?\n?", "", text).strip()
    return json.loads(text)


def evaluate_answers(topic: str, questions: list, answers: list) -> dict:
    """Evaluate MCQ answers and provide feedback"""
    qa_pairs = []
    for i, (q, a) in enumerate(zip(questions, answers)):
        qa_pairs.append({
            "question": q.get("question", ""),
            "correct": q.get("correct_answer", ""),
            "user_answer": a,
            "options": q.get("options", [])
        })

    prompt = f"""Evaluate these MCQ answers for topic "{topic}".

Q&A pairs: {json.dumps(qa_pairs)}

Return ONLY valid JSON:
{{
  "score": <number 0-100>,
  "correct_count": <number>,
  "total": {len(questions)},
  "grade": "A/B/C/D/F",
  "feedback": "overall feedback",
  "weak_areas": ["area1", "area2"],
  "strong_areas": ["area1"],
  "question_results": [
    {{"id": 1, "correct": true/false, "explanation": "brief explanation"}}
  ],
  "recommendations": ["study topic1", "practice more on topic2"]
}}"""
    response = model.generate_content(prompt)
    text = response.text.strip()
    text = re.sub(r"```(?:json)?\n?", "", text).strip()
    return json.loads(text)


def recommend_content(topic: str, content_type: str = "all") -> dict:
    """Recommend learning resources for a topic"""
    prompt = f"""Recommend learning resources for "{topic}". Content type filter: {content_type}.

Return ONLY valid JSON:
{{
  "topic": "{topic}",
  "resources": {{
    "youtube_channels": [
      {{"name": "Channel Name", "url": "https://youtube.com/@channel", "why": "reason"}}
    ],
    "articles": [
      {{"title": "Article Title", "url": "https://example.com", "source": "Medium/Dev.to/etc", "why": "reason"}}
    ],
    "documentation": [
      {{"name": "Official Docs", "url": "https://docs.example.com", "why": "reason"}}
    ],
    "courses": [
      {{"name": "Course Name", "platform": "Coursera/Udemy/etc", "url": "https://...", "free": true/false}}
    ]
  }},
  "learning_order": ["start with X", "then Y", "finally Z"]
}}"""
    response = model.generate_content(prompt)
    text = response.text.strip()
    text = re.sub(r"```(?:json)?\n?", "", text).strip()
    return json.loads(text)
