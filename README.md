# LearnAI - Personalized AI Learning Platform

AI learning assistant powered by Gemini Flash, FastAPI, and a Streamlit UI.

---

## Architecture

```
User -> Streamlit UI or API client
       -> FastAPI (port 8000)
       -> Orchestrator routes
       -> LLM Controller (Gemini Flash)
       -> In-memory Tracking
```

---

## Setup

### 1) Install dependencies

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 2) Configure environment

Create/update `.env`:

```
GEMINI_API_KEY=your-actual-key-here
```

Get key: [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

### 3) Run backend API

```bash
.venv/bin/uvicorn main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 4) Run Streamlit app (optional UI)

```bash
.venv/bin/streamlit run streamlit_app.py
```

---

## API Endpoints

| Method | Endpoint                            | Description                         |
| ------ | ----------------------------------- | ----------------------------------- |
| POST   | `/api/plan/generate`                | Generate weekly roadmap             |
| GET    | `/api/plan/{user_id}`               | Fetch saved plan                    |
| POST   | `/api/doubt`                        | Answer learning doubts              |
| POST   | `/api/mcq/generate`                 | Generate MCQ questions              |
| POST   | `/api/mcq/evaluate`                 | Evaluate answers and auto-save score|
| POST   | `/api/content/recommend`            | Get resource recommendations        |
| POST   | `/api/chat`                         | Universal chat (intent-based)       |
| GET    | `/api/tracking/dashboard/{user_id}` | Performance dashboard               |
| POST   | `/api/tracking/score`               | Save score manually                 |
| POST   | `/api/tracking/complete-topic`      | Mark topic as completed             |

---

## Testing (Integration + Smoke)

### 1) Run integration tests

```bash
.venv/bin/pytest -q
```

Current suite (`test_integration.py`) verifies:
- API health endpoint works
- plan generation + retrieval flow
- MCQ evaluation updates tracking dashboard

### 2) Manual API smoke test

Start backend first, then run:

```bash
curl http://localhost:8000/
```

Expected:

```json
{"status":"AI Learning Platform Running"}
```

### 3) Manual tracking flow check

```bash
curl -X POST http://localhost:8000/api/tracking/score \
  -H "Content-Type: application/json" \
  -d '{"user_id":"demo_user","topic":"Python","score":4,"total":5}'

curl http://localhost:8000/api/tracking/dashboard/demo_user
```

You should see `total_tests_taken` increase and `score_history` include the new entry.

---

## Project Structure

```
Autonomous Learning/
├── main.py                # FastAPI app entry point
├── orchestrator.py        # Main API routes
├── tracking.py            # Tracking service + tracking router
├── llm_controller.py      # Gemini integration
├── schemas.py             # Pydantic request/response models
├── config.py              # Reads GEMINI_API_KEY
├── streamlit_app.py       # Streamlit UI
├── test_integration.py    # Integration tests
├── requirements.txt
└── .env
```

