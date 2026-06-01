from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import AgentRun, Conversation, Message, ToolExecution


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_conversation(self, title: str | None = None) -> Conversation:
        conversation = Conversation(title=title or "New conversation")
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def list_conversations(self, limit: int = 50) -> list[Conversation]:
        stmt = select(Conversation).order_by(Conversation.updated_at.desc()).limit(limit)
        return list(self.db.scalars(stmt))

    def get_conversation(self, conversation_id: UUID) -> Conversation | None:
        return self.db.get(Conversation, conversation_id)

    def add_message(
        self,
        conversation_id: UUID,
        role: str,
        content: str,
        metadata: dict | None = None,
    ) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            metadata_=metadata or {},
        )
        conversation = self.db.get(Conversation, conversation_id)
        if conversation:
            conversation.updated_at = datetime.now(timezone.utc)
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def get_messages(self, conversation_id: UUID, limit: int | None = None) -> list[Message]:
        if limit:
            stmt = (
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.desc())
                .limit(limit)
            )
            messages = list(self.db.scalars(stmt))
            return list(reversed(messages))
        stmt = select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.asc())
        return list(self.db.scalars(stmt))


class AgentRunRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_run(self, conversation_id: UUID, request_id: str, user_message_id: UUID) -> AgentRun:
        run = AgentRun(conversation_id=conversation_id, request_id=request_id, user_message_id=user_message_id)
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def finish_run(
        self,
        agent_run_id: UUID,
        status: str,
        assistant_message_id: UUID | None = None,
        error_message: str | None = None,
        metadata: dict | None = None,
    ) -> AgentRun:
        run = self.db.get(AgentRun, agent_run_id)
        if run is None:
            raise ValueError(f"Agent run not found: {agent_run_id}")
        run.status = status
        run.assistant_message_id = assistant_message_id
        run.error_message = error_message
        run.metadata_ = metadata or {}
        run.ended_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(run)
        return run

    def add_tool_execution(
        self,
        agent_run_id: UUID,
        tool_name: str,
        input_summary: dict,
        output_summary: dict,
        status: str,
        error_message: str | None = None,
    ) -> ToolExecution:
        execution = ToolExecution(
            agent_run_id=agent_run_id,
            tool_name=tool_name,
            input_summary=input_summary,
            output_summary=output_summary,
            status=status,
            error_message=error_message,
            ended_at=datetime.now(timezone.utc),
        )
        self.db.add(execution)
        self.db.commit()
        self.db.refresh(execution)
        return execution
