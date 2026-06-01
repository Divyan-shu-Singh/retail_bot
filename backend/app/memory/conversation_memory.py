from uuid import UUID

from backend.app.config import get_settings
from backend.app.db.repositories import ConversationRepository


def load_recent_messages(repo: ConversationRepository, conversation_id: UUID) -> list[dict]:
    settings = get_settings()
    messages = repo.get_messages(conversation_id, limit=settings.memory_message_limit)
    return [
        {
            "role": message.role,
            "content": message.content,
            "created_at": message.created_at.isoformat(),
            "metadata": message.metadata_,
        }
        for message in messages
    ]
