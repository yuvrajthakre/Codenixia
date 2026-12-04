from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine, String, Integer, DateTime, Text, Boolean, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from src.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class Lead(Base):
    __tablename__ = "leads"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(40), default="")
    organization: Mapped[str] = mapped_column(String(160), default="")
    interest: Mapped[str] = mapped_column(String(100), default="Other")
    message: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(80), default="Website form")
    status: Mapped[str] = mapped_column(String(30), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Activity(Base):
    __tablename__ = "activities"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), default="")
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    embedding_profile: Mapped[str] = mapped_column(String(255), default="")
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    error: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

class ChatInteraction(Base):
    __tablename__ = "chat_interactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question: Mapped[str] = mapped_column(String(300), nullable=False)
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    course: Mapped[str] = mapped_column(String(120), default="")
    answered: Mapped[bool] = mapped_column(Boolean, default=False)
    interested: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

def format_utc_timestamp(value):
    """Format database timestamps as UTC, including the timezone label.

    SQLite may return timezone-aware DateTime values as naive datetimes.
    The application writes UTC values, so naive values from this database
    are interpreted as UTC rather than converted from the server timezone.
    """
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.strftime("%Y-%m-%d %H:%M:%S UTC")


def init_db():
    Base.metadata.create_all(engine)

def log_activity(event, details=""):
    with SessionLocal() as db:
        db.add(Activity(event=event, details=details))
        db.commit()

def list_leads():
    with SessionLocal() as db:
        rows = db.scalars(select(Lead).order_by(Lead.created_at.desc())).all()
        return [{"id":x.id,"name":x.name,"email":x.email,"phone":x.phone,
                 "organization":x.organization,"interest":x.interest,"message":x.message,
                 "source":x.source,"status":x.status,"created_at":format_utc_timestamp(x.created_at)}
                for x in rows]

def list_activities(limit=30):
    with SessionLocal() as db:
        rows = db.scalars(select(Activity).order_by(Activity.created_at.desc()).limit(limit)).all()
        return [{"event":x.event,"details":x.details,"created_at":format_utc_timestamp(x.created_at)}
                for x in rows]

def get_dashboard_stats():
    with SessionLocal() as db:
        total = db.scalar(select(func.count(Lead.id))) or 0
        counts = {status: db.scalar(select(func.count(Lead.id)).where(Lead.status == status)) or 0
                  for status in ["new","contacted","qualified","converted","closed"]}
        return {"total":total, **counts}

def save_knowledge_document(
    source_id,
    name,
    file_path,
    content_hash,
    chunk_count,
    status,
    error="",
    embedding_profile="",
):
    with SessionLocal() as db:
        document = db.scalar(
            select(KnowledgeDocument).where(KnowledgeDocument.source_id == source_id)
        )
        if document is None:
            document = KnowledgeDocument(source_id=source_id, name=name)
            db.add(document)
        document.name = name
        document.file_path = file_path
        document.content_hash = content_hash
        document.embedding_profile = embedding_profile
        document.chunk_count = chunk_count
        document.status = status
        document.error = error
        db.commit()
        return document.id

def list_knowledge_documents():
    with SessionLocal() as db:
        rows = db.scalars(
            select(KnowledgeDocument).order_by(KnowledgeDocument.name)
        ).all()
        return [
            {
                "id": row.id,
                "source_id": row.source_id,
                "name": row.name,
                "file_path": row.file_path,
                "content_hash": row.content_hash,
                "embedding_profile": row.embedding_profile,
                "chunk_count": row.chunk_count,
                "status": row.status,
                "error": row.error,
                "updated_at": format_utc_timestamp(row.updated_at),
            }
            for row in rows
        ]

def delete_knowledge_document_record(source_id):
    with SessionLocal() as db:
        row = db.scalar(
            select(KnowledgeDocument).where(KnowledgeDocument.source_id == source_id)
        )
        if row is not None:
            db.delete(row)
            db.commit()

def record_chat_interaction(question, session_id, course="", answered=False, interested=False):
    with SessionLocal() as db:
        db.add(
            ChatInteraction(
                question=question[:300],
                session_id=session_id,
                course=course,
                answered=answered,
                interested=interested,
            )
        )
        db.commit()

def chat_requests_in_last_minute(session_id):
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=1)
    if settings.database_url.startswith("sqlite"):
        cutoff = cutoff.replace(tzinfo=None)
    with SessionLocal() as db:
        return db.scalar(
            select(func.count(ChatInteraction.id)).where(
                ChatInteraction.session_id == session_id,
                ChatInteraction.created_at >= cutoff,
            )
        ) or 0

def get_chat_analytics():
    with SessionLocal() as db:
        total_questions = db.scalar(select(func.count(ChatInteraction.id))) or 0
        conversations = db.scalar(
            select(func.count(func.distinct(ChatInteraction.session_id)))
        ) or 0
        unanswered = db.scalar(
            select(func.count(ChatInteraction.id)).where(ChatInteraction.answered.is_(False))
        ) or 0
        interested = db.scalar(
            select(func.count(func.distinct(ChatInteraction.session_id))).where(
                ChatInteraction.interested.is_(True)
            )
        ) or 0
        questions = db.execute(
            select(ChatInteraction.question, func.count(ChatInteraction.id).label("count"))
            .group_by(ChatInteraction.question)
            .order_by(func.count(ChatInteraction.id).desc())
            .limit(5)
        ).all()
        courses = db.execute(
            select(ChatInteraction.course, func.count(ChatInteraction.id).label("count"))
            .where(ChatInteraction.course != "")
            .group_by(ChatInteraction.course)
            .order_by(func.count(ChatInteraction.id).desc())
            .limit(10)
        ).all()
        chatbot_leads = db.scalar(
            select(func.count(Lead.id)).where(Lead.source == "Chatbot")
        ) or 0
        return {
            "conversations": conversations,
            "questions": total_questions,
            "unanswered": unanswered,
            "interested": interested,
            "chatbot_leads": chatbot_leads,
            "top_questions": [{"question": row[0], "count": row[1]} for row in questions],
            "top_courses": [{"course": row[0], "count": row[1]} for row in courses],
        }
