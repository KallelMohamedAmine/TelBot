from fastapi import APIRouter, Depends, HTTPException

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db import get_db
from app.services import session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])

class SessionSummary(BaseModel):
    id: str
    title: str | None
    created_at: str
    updated_at: str

class MessageOut(BaseModel):
    id: str
    role: str
    text: str
    sources: list | None = None
    mode: str | None = None
    created_at: str
    
class SessionDetail(BaseModel):
    id: str
    title: str | None
    created_at: str
    updated_at: str
    messages: list[MessageOut]

def _iso(dt) -> str:
    return dt.isoformat() if dt else ""

@router.get("", response_model=list[SessionSummary])
def list_sessions(db: Session = Depends(get_db)):
    sessions = session_service.list_sessions(db)
    return [
        SessionSummary(
            id=s.id,
            title=s.title,
            created_at=_iso(s.created_at),
            updated_at=_iso(s.updated_at),
        )
        for s in sessions
    ]

@router.post("", response_model=SessionSummary)
def create_session(db: Session = Depends(get_db)):
    s = session_service.create_session(db)
    return SessionSummary(
        id=s.id,
        title=s.title,
        created_at=_iso(s.created_at),
        updated_at=_iso(s.updated_at),
    )

@router.get("/{session_id}", response_model=SessionDetail)
def get_session(session_id: str, db: Session = Depends(get_db)):
    import json
    s = session_service.get_session(db, session_id)
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found")
    messages = []
    for m in s.messages:
        sources = None
        if m.sources_json:
            try:
                sources = json.loads(m.sources_json)
            except json.JSONDecodeError:
                sources = None
        messages.append(
            MessageOut(
                id=m.id,
                role=m.role,
                text=m.text,
                sources=sources,
                mode=m.mode,
                created_at=_iso(m.created_at),
            )
        )
    return SessionDetail(
        id=s.id,
        title=s.title,
        created_at=_iso(s.created_at),
        updated_at=_iso(s.updated_at),
        messages=messages,
    )
    
    
    
@router.delete("/{session_id}")
def delete_session(session_id: str, db: Session = Depends(get_db)):
    ok = session_service.delete_session(db, session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "deleted", "id": session_id}













































