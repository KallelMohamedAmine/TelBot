
import json


from pydantic import BaseModel ,Field
from fastapi import APIRouter , HTTPException


from fastapi.responses import StreamingResponse
from app.services.chat_service import answer_question,answer_question_stream
from app.db import SessionLocal
from app.services import session_service

router = APIRouter(prefix = "/chat" , tags = ["chat"])


class ChatMessage(BaseModel):
    role: str   
    text: str
    
    
class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User question")
    top_k: int = Field(5, ge=1, le=20, description="Number of chunks to retrieve")
    history: list[ChatMessage] = []
    session_id: str | None = None

def _persist_turn(
    session_id: str | None,
    question: str,
    answer: str,
    sources: list,
    mode: str,
) -> None:
    """Save user+bot to SQLite if the client sent a session_id. Never break chat on DB errors."""
    if not session_id:
        return
    db = SessionLocal()
    try:
        session_service.save_user_and_bot_turn(
            db,
            session_id=session_id,
            question=question,
            answer=answer,
            sources=sources,
            mode=mode,
        )
    except Exception as exc:
        # Log-style print is enough for internship; chat answer already went to the user
        print(f"[session] failed to save turn: {exc}")
    finally:
        db.close()




@router.post("")
async def chat(request:ChatRequest):
    question = request.question.strip()
    
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    try:
        result = await answer_question(
            question=question,
            top_k=request.top_k,
            history=[m.model_dump() for m in request.history],
        )
        _persist_turn(
            request.session_id,
            question,
            result["answer"],
            result.get("sources") or [],
            result.get("mode") or "grounded",
        )
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}")



async def _stream_and_persist(request: ChatRequest):
    """
    Yield the same NDJSON lines as before, but buffer the full answer
    so we can save it when the sources line arrives.
    """
    question = request.question.strip()
    history = [m.model_dump() for m in request.history]
    answer_parts: list[str] = []
    sources: list = []
    mode = "grounded"
    async for line in answer_question_stream(question, request.top_k, history):
        yield line
        # Each line is JSON + "\n"
        raw = line.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if msg.get("type") == "token":
            answer_parts.append(msg.get("content") or "")
        elif msg.get("type") == "sources":
            sources = msg.get("sources") or []
            mode = msg.get("mode") or "grounded"
    _persist_turn(
        request.session_id,
        question,
        "".join(answer_parts),
        sources,
        mode,
    )  
    
@router.post("/stream")
async def chat_stream(request:ChatRequest):
    question = request.question.strip()
    
    if not question:
        raise HTTPException(status_code = 400, detail ="Question cannot be empty.")
    return StreamingResponse(
        _stream_and_persist(request),
        media_type="application/x-ndjson",
    )
    