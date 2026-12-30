import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from sqlalchemy import select, delete
from app.database import SessionLocal
from app.models import ChatSessionRecord, ChatMessageRecord

class ChatMessageInternal(BaseModel):
    id: str
    role: str
    content: str
    timestamp: str

class ChatSessionInternal(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    messages: List[ChatMessageInternal] = []
    is_pinned: bool = False

class SessionService:
    def _to_session(self, row, db) -> ChatSessionInternal:
        messages = db.scalars(select(ChatMessageRecord).where(ChatMessageRecord.session_id == row.id).order_by(ChatMessageRecord.timestamp)).all()
        return ChatSessionInternal(
            id=row.id, title=row.title,
            created_at=row.created_at.isoformat(), updated_at=row.updated_at.isoformat(),
            messages=[ChatMessageInternal(id=m.id, role=m.role, content=m.content, timestamp=m.timestamp.strftime('%I:%M %p')) for m in messages],
            is_pinned=bool(getattr(row, 'is_pinned', 0))
        )

    def create_session(self, title='New Career Guidance Session', user_id: Optional[str] = None):
        now = datetime.utcnow(); sid = f'session_{uuid.uuid4().hex}'
        with SessionLocal() as db:
            row = ChatSessionRecord(id=sid, user_id=user_id, title=title, created_at=now, updated_at=now)
            db.add(row); db.commit(); db.refresh(row)
            return self._to_session(row, db)

    def get_session(self, session_id: str, user_id: Optional[str] = None):
        with SessionLocal() as db:
            stmt = select(ChatSessionRecord).where(ChatSessionRecord.id == session_id)
            if user_id: stmt = stmt.where(ChatSessionRecord.user_id == user_id)
            row = db.scalar(stmt)
            return self._to_session(row, db) if row else None

    def get_all_sessions(self, user_id: Optional[str] = None):
        with SessionLocal() as db:
            stmt = select(ChatSessionRecord).order_by(ChatSessionRecord.is_pinned.desc(), ChatSessionRecord.updated_at.desc())
            if user_id: stmt = stmt.where(ChatSessionRecord.user_id == user_id)
            rows = db.scalars(stmt).all()
            return [self._to_session(r, db) for r in rows]

    def set_pinned(self, session_id: str, user_id: str, pinned: bool):
        with SessionLocal() as db:
            stmt = select(ChatSessionRecord).where(ChatSessionRecord.id == session_id, ChatSessionRecord.user_id == user_id)
            row = db.scalar(stmt)
            if not row:
                return None
            row.is_pinned = 1 if pinned else 0
            db.commit(); db.refresh(row)
            return self._to_session(row, db)

    def delete_session(self, session_id: str, user_id: Optional[str] = None):
        with SessionLocal() as db:
            stmt = select(ChatSessionRecord).where(ChatSessionRecord.id == session_id)
            if user_id: stmt = stmt.where(ChatSessionRecord.user_id == user_id)
            row = db.scalar(stmt)
            if not row: return False
            db.execute(delete(ChatMessageRecord).where(ChatMessageRecord.session_id == session_id))
            db.delete(row); db.commit(); return True

    def clear_all_sessions(self, user_id: Optional[str] = None):
        with SessionLocal() as db:
            stmt = select(ChatSessionRecord)
            if user_id: stmt = stmt.where(ChatSessionRecord.user_id == user_id)
            rows = db.scalars(stmt).all()
            for row in rows:
                db.execute(delete(ChatMessageRecord).where(ChatMessageRecord.session_id == row.id))
                db.delete(row)
            db.commit()

    def add_message(self, session_id: str, role: str, content: str):
        with SessionLocal() as db:
            session = db.get(ChatSessionRecord, session_id)
            if not session: raise ValueError('Chat session not found.')
            if session.title == 'New Career Guidance Session' and role == 'user':
                session.title = content[:30] + ('...' if len(content) > 30 else '')
            now = datetime.utcnow(); mid = f'msg_{uuid.uuid4().hex}'
            msg = ChatMessageRecord(id=mid, session_id=session_id, role=role, content=content, timestamp=now)
            session.updated_at = now; db.add(msg); db.commit(); db.refresh(msg)
            return ChatMessageInternal(id=mid, role=role, content=content, timestamp=now.strftime('%I:%M %p'))

session_service = SessionService()
