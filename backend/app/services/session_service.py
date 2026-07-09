import json
from datetime import datetime,timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat import ChatMessage,ChatSession

def _utcnow()-> datetime:
    return datetime.now(timezone.utc)

def title_from_question(question: str, max_words: int = 8) -> str:
    words = question.strip().split()
    if not words:
        return "New chat"
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "…"


def create_session(db: Session) -> ChatSession:
    session = ChatSession()
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def list_sessions(db: Session, limit: int = 50) -> list[ChatSession]:
   
    stmt = (
        select(ChatSession)
        .order_by(ChatSession.updated_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def get_session(db: Session, session_id: str) -> ChatSession | None:
    return db.get(ChatSession, session_id)



def delete_session(db: Session, session_id: str) -> bool:
    session = db.get(ChatSession, session_id)
    if session is None:
        return False
    db.delete(session)  # cascade deletes messages
    db.commit()
    return True



def save_user_and_bot_turn(
    db: Session,
    session_id: str,
    question: str,
    answer: str,
    sources: list[dict] | None = None,
    mode: str | None = None,
) -> ChatSession:
    """
    After a chat completes:
    1. ensure session exists
    2. save user message
    3. set title if still empty
    4. save bot message (sources as JSON string)
    """
    session = db.get(ChatSession, session_id)
    if session is None:
        raise ValueError(f"Session not found: {session_id}")
    db.add(
        ChatMessage(
            session_id=session_id,
            role="user",
            text=question,
        )
    )
    if not session.title:
        session.title = title_from_question(question)
    sources_json = json.dumps(sources) if sources else None
    db.add(
        ChatMessage(
            session_id=session_id,
            role="bot",
            text=answer,
            sources_json=sources_json,
            mode=mode,
        )
    )
    session.updated_at = _utcnow()
    db.commit()
    db.refresh(session)
    return session