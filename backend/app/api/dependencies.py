from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from backend.app.db.session import get_chat_db
from backend.app.services.conversation_service import ConversationService


DbSession = Annotated[Session, Depends(get_chat_db)]


def get_conversation_service(db: DbSession) -> ConversationService:
    return ConversationService(db)
