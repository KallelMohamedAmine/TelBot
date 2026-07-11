import json
from datetime import datetime,timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat import ChatMessage, ChatSession


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def title_from_question(question: str, max_words: int = 8) -> str:
    words = question.strip().split()
    if not words:
        return "New chat"
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "…"


def delete_empty_sessions(
    db: Session,
    *,
    keep_id: str | None = None,
    keep_newest: bool = False,
) -> int:
    """
    Remove sessions with no messages (orphan 'New chat' entries).

    - keep_id: never delete this session
    - keep_newest=True: keep the single newest empty draft (at most one 'New chat')
    - keep_newest=False and keep_id=None: delete all empty sessions
    """
    empties = list(
        db.scalars(
            select(ChatSession)
            .where(~ChatSession.id.in_(select(ChatMessage.session_id).distinct()))
            .order_by(ChatSession.updated_at.desc())
        ).all()
    )

    to_delete = empties
    if keep_id:
        to_delete = [s for s in empties if s.id != keep_id]
    elif keep_newest and empties:
        to_delete = empties[1:]  # keep empties[0], drop the rest

    deleted = 0
    for session in to_delete:
        db.delete(session)
        deleted += 1
    if deleted:
        db.commit()
    return deleted


def create_session(db: Session) -> ChatSession:
    # Clear blank drafts, then make one session (called on first user prompt)
    delete_empty_sessions(db, keep_newest=False)
    session = ChatSession()
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def list_sessions(db: Session, limit: int = 50) -> list[ChatSession]:
    # Never show empty drafts in the sidebar (ChatGPT-style)
    delete_empty_sessions(db, keep_newest=False)
    stmt = (
        select(ChatSession)
        .where(ChatSession.id.in_(select(ChatMessage.session_id).distinct()))
        .order_by(ChatSession.pinned.desc(), ChatSession.updated_at.desc())
        .limit(limit)
    )
    return list(db.scalars(stmt).all())


def get_session(db: Session, session_id: str) -> ChatSession | None:
    return db.get(ChatSession, session_id)


def set_session_pinned(db: Session, session_id: str, pinned: bool) -> ChatSession | None:
    session = db.get(ChatSession, session_id)
    if session is None:
        return None
    session.pinned = pinned
    session.updated_at = _utcnow()
    db.commit()
    db.refresh(session)
    return session


def delete_session(db: Session, session_id: str) -> bool:
    session = db.get(ChatSession, session_id)
    if session is None:
        return False
    db.delete(session)  # cascade deletes messages
    db.commit()
    return True


def delete_all_sessions(db: Session) -> int:
    """Remove every conversation (messages cascade)."""
    sessions = list(db.scalars(select(ChatSession)).all())
    count = len(sessions)
    for session in sessions:
        db.delete(session)
    db.commit()
    return count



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