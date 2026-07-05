
from pydantic import BaseModel ,Field
from fastapi import APIRouter , HTTPException


from fastapi.responses import StreamingResponse
from app.services.chat_service import answer_question,answer_question_stream


router = APIRouter(prefix = "/chat" , tags = ["chat"])


class ChatMessage(BaseModel):
    role: str   
    text: str
    
    
class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, description="User question")
    top_k: int = Field(5, ge=1, le=20, description="Number of chunks to retrieve")
    history: list[ChatMessage] = []
    
    
@router.post("")
async def chat(request:ChatRequest):
    question = request.question.strip()
    
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    try:
        result = await answer_question(question = question,top_k=request.top_k, history = [m.model_dump() for m in request.history])
        return result
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chat failed: {exc}")
    
    
@router.post("/stream")
async def chat_stream(request:ChatRequest):
    question = request.question.strip()
    
    if not question:
        raise HTTPException(status_code = 400, detail ="Question cannot be empty.")
    return StreamingResponse(
        answer_question_stream(question,request.top_k,
        history=[m.model_dump() for m in request.history]),
        media_type="application/x-ndjson",
    )
    