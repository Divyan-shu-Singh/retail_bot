from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.config import get_settings


settings = get_settings()

chat_engine = create_engine(settings.chat_database_url, pool_pre_ping=True)
retail_engine = create_engine(settings.retail_database_url, pool_pre_ping=True)

ChatSessionLocal = sessionmaker(bind=chat_engine, autocommit=False, autoflush=False)


def get_chat_db() -> Session:
    db = ChatSessionLocal()
    try:
        yield db
    finally:
        db.close()
