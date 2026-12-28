"""Persistência do histórico de conversas (SQLite por padrão, PostgreSQL opcional)."""
from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATABASE_URL = f"sqlite:///{BASE_DIR / 'chatbot.db'}"

DATABASE_URL = os.getenv("DATABASE_URL") or DEFAULT_DATABASE_URL
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(String(64), index=True, nullable=False)
    role = Column(String(16), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def add_message(conversation_id: str, role: str, content: str) -> Message:
    with get_session() as session:
        msg = Message(conversation_id=conversation_id, role=role, content=content)
        session.add(msg)
        session.flush()
        return msg


def get_history(conversation_id: str | None = None, limit: int = 200) -> list[Message]:
    with get_session() as session:
        query = session.query(Message)
        if conversation_id:
            query = query.filter(Message.conversation_id == conversation_id)
        rows = (
            query.order_by(Message.id.asc())
            .limit(limit)
            .all()
        )
        return rows
