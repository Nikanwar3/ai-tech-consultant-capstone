from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from app.escalation import list_escalations, resolve_escalation
from app.models import AskRequest, AskResponse, HealthResponse, ResolveEscalationRequest, RefreshSummary
from app.refresh import last_refresh_at, run_refresh, start_scheduler
from app.brain import answer_question
from app.vectorstore import count as indexed_count


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield


app = FastAPI(title="Knowledge Brain", version="1.0", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        articles_indexed=indexed_count(),
        last_refresh=last_refresh_at(),
    )


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="question must not be empty")
    return answer_question(req.question, top_k=req.top_k)


@app.get("/escalations")
def get_escalations(status: str | None = None):
    return list_escalations(status=status)


@app.post("/escalations/{escalation_id}/resolve")
def resolve(escalation_id: str, req: ResolveEscalationRequest):
    ok = resolve_escalation(escalation_id, req.answer)
    if not ok:
        raise HTTPException(status_code=404, detail="escalation not found")
    return {"status": "resolved", "escalation_id": escalation_id}


@app.post("/refresh", response_model=RefreshSummary)
async def refresh(full: bool = False):
    return await run_refresh(full=full)
