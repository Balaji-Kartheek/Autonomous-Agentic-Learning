from fastapi import APIRouter, HTTPException
from schemas import (
    UserMessage, PlanRequest, MCQRequest,
    EvaluateRequest, ContentRequest, DoubtRequest
)
import llm_controller
import tracking as tracking_svc

router = APIRouter()


@router.post("/chat")
async def chat(payload: UserMessage):
    """Universal chat endpoint — orchestrator routes automatically"""
    try:
        intent_data = llm_controller.detect_intent(payload.message)
        intent = intent_data.get("intent", "answer_doubt")
        entities = intent_data.get("entities", {})

        if intent == "answer_doubt":
            result = llm_controller.answer_doubt(
                payload.message,
                entities.get("topic", "")
            )
            return {"intent": intent, "data": result}

        elif intent == "generate_mcq":
            topic = entities.get("topic", payload.message)
            result = llm_controller.generate_mcq(topic)
            return {"intent": intent, "data": result}

        elif intent == "recommend_content":
            topic = entities.get("topic", payload.message)
            result = llm_controller.recommend_content(topic)
            return {"intent": intent, "data": result}

        else:
            result = llm_controller.answer_doubt(payload.message)
            return {"intent": "answer_doubt", "data": result}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/plan/generate")
async def generate_plan(payload: PlanRequest):
    """Generate a personalized learning roadmap"""
    try:
        plan = llm_controller.generate_roadmap(
            payload.goal,
            payload.current_level,
            payload.available_hours_per_week
        )
        tracking_svc.save_plan(payload.user_id, plan)
        return {"success": True, "data": plan}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plan/{user_id}")
async def get_plan(user_id: str):
    """Get user's saved learning plan"""
    plan = tracking_svc.get_plan(user_id)
    if not plan:
        return {"success": False, "message": "No plan found. Generate one first."}
    return {"success": True, "data": plan}


@router.post("/doubt")
async def ask_doubt(payload: DoubtRequest):
    """Answer a learning doubt with context-aware explanation"""
    try:
        result = llm_controller.answer_doubt(payload.question, payload.topic_context)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mcq/generate")
async def generate_mcq(payload: MCQRequest):
    """Generate MCQ questions for a topic"""
    try:
        result = llm_controller.generate_mcq(
            payload.topic,
            payload.num_questions,
            payload.difficulty
        )
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/mcq/evaluate")
async def evaluate_mcq(payload: EvaluateRequest):
    """Evaluate submitted MCQ answers"""
    try:
        result = llm_controller.evaluate_answers(
            payload.topic,
            payload.questions,
            payload.answers
        )
        # Auto-save score
        tracking_svc.save_score(
            payload.user_id,
            payload.topic,
            result.get("correct_count", 0),
            result.get("total", len(payload.questions))
        )
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/content/recommend")
async def recommend_content(payload: ContentRequest):
    """Recommend learning resources for a topic"""
    try:
        result = llm_controller.recommend_content(payload.topic, payload.content_type)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
