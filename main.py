from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import orchestrator
import tracking

app = FastAPI(title="AI Learning Platform", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(orchestrator.router, prefix="/api", tags=["Orchestrator"])
app.include_router(tracking.router, prefix="/api/tracking", tags=["Tracking"])

@app.get("/")
def root():
    return {"status": "AI Learning Platform Running"}
