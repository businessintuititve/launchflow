"""Optional FastAPI surface for the reasoning system."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from .audit.log import AuditLogger
from .knowledge.base import KnowledgeBase
from .reasoning.engine import ReasoningSession


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    turn_id: str
    safety_alert: bool
    hypotheses: list[dict[str, Any]]
    evidence_gaps: list[dict[str, Any]]
    questions: list[str]
    action_allowed: bool
    action_reason: str


# Simple in-memory session store for the prototype.
sessions: dict[str, ReasoningSession] = {}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    app.state.kb = KnowledgeBase()
    app.state.logger = AuditLogger()
    yield


app = FastAPI(title="gpt-oss-psychiatry", version="0.1.0", lifespan=lifespan)


def _get_or_create_session(session_id: str | None) -> tuple[str, ReasoningSession]:
    sid = session_id or "default"
    if sid not in sessions:
        sessions[sid] = ReasoningSession(
            knowledge=app.state.kb,
            audit_logger=app.state.logger,
        )
    return sid, sessions[sid]


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    sid, session = _get_or_create_session(req.session_id)
    result = session.process_input(req.message)
    return ChatResponse(
        session_id=sid,
        turn_id=result.turn_id,
        safety_alert=result.safety.is_interrupt(),
        hypotheses=[h.model_dump() for h in result.hypotheses],
        evidence_gaps=[g.model_dump() for g in result.evidence_gaps],
        questions=[q.text for q in result.questions],
        action_allowed=result.clinical_action_allowed,
        action_reason=result.clinical_action_reason,
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
