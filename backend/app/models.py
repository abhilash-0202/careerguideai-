from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Integer, JSON, UniqueConstraint
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = 'users'
    id = Column(String(64), primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    salt = Column(String(64), nullable=False)
    password_hash = Column(String(128), nullable=False)
    department = Column(String(160), nullable=False, default='')
    token = Column(String(100), nullable=True, unique=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

class UserProfileRecord(Base):
    __tablename__ = 'user_profiles'
    user_id = Column(String(64), ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    data = Column(JSON, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

class ChatSessionRecord(Base):
    __tablename__ = 'chat_sessions'
    id = Column(String(100), primary_key=True)
    user_id = Column(String(64), ForeignKey('users.id', ondelete='CASCADE'), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_pinned = Column(Integer, nullable=False, default=0)

class ChatMessageRecord(Base):
    __tablename__ = 'chat_messages'
    id = Column(String(100), primary_key=True)
    session_id = Column(String(100), ForeignKey('chat_sessions.id', ondelete='CASCADE'), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


class CareerRecord(Base):
    __tablename__ = 'careers'
    id = Column(String(100), primary_key=True)
    name = Column(String(200), nullable=False, index=True)
    category = Column(String(160), nullable=False, index=True)
    data = Column(JSON, nullable=False)
