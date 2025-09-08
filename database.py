from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy import create_engine, Column, Integer, BigInteger, String, Text, DateTime, ForeignKey, select, and_
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from constants import DATABASE_URL
from messages import QUESTIONNAIRE_QUESTIONS

engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255))
    name = Column(String(255))
    age = Column(Integer)
    location = Column(String(255))
    status = Column(String(32), default="new")  # new|in_progress|finished
    progress = Column(Integer, default=0)       # index of current question
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    answers = relationship("Answer", back_populates="user", cascade="all, delete-orphan")

class Answer(Base):
    __tablename__ = "answers"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, nullable=False)
    answer = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="answers")

def init_db():
    Base.metadata.create_all(bind=engine)

def get_or_create_user(session, telegram_id: int, username: Optional[str]) -> User:
    user = session.execute(select(User).where(User.telegram_id == telegram_id)).scalar_one_or_none()
    if user is None:
        user = User(telegram_id=telegram_id, username=username, status="new", progress=0)
        session.add(user)
        session.commit()
        session.refresh(user)
    return user

def update_user_intro(session, user: User, name: Optional[str]=None, age: Optional[int]=None, location: Optional[str]=None):
    if name is not None: user.name = name
    if age is not None: user.age = age
    if location is not None: user.location = location
    user.updated_at = datetime.utcnow()
    session.commit()

def set_status(session, user: User, status: str):
    user.status = status
    user.updated_at = datetime.utcnow()
    session.commit()

def set_progress(session, user: User, progress: int):
    user.progress = progress
    user.updated_at = datetime.utcnow()
    session.commit()

def save_answer(session, user: User, question_id: int, answer: str):
    a = Answer(user_id=user.id, question_id=question_id, answer=answer)
    session.add(a)
    user.updated_at = datetime.utcnow()
    session.commit()

def get_answers_concat(session, user: User) -> str:
    rows = session.execute(select(Answer).where(Answer.user_id == user.id).order_by(Answer.question_id)).scalars().all()
    lines = []
    for r in rows:
        lines.append(f"Q{r.question_id}: {r.answer}")
    return "\n".join(lines)

def users_needing_reminders(session, hours: int) -> List[User]:
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    stmt = select(User).where(
        and_(
            User.status == "in_progress", 
            User.updated_at < cutoff,
            User.progress < len(QUESTIONNAIRE_QUESTIONS)
        )
    )
    return session.execute(stmt).scalars().all()
