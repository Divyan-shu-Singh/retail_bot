from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str


class CreateConversationRequest(BaseModel):
    title: str | None = None


class ConversationSummary(BaseModel):
    conversation_id: UUID
    title: str | None
    created_at: datetime
    updated_at: datetime


class CreateConversationResponse(ConversationSummary):
    pass


class ListConversationsResponse(BaseModel):
    conversations: list[ConversationSummary]


class MessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    created_at: datetime
    metadata: dict = Field(default_factory=dict)


class ConversationResponse(BaseModel):
    conversation_id: UUID
    title: str | None
    messages: list[MessageResponse]


class SendMessageRequest(BaseModel):
    message: str = Field(min_length=1)


class ToolSummary(BaseModel):
    tool_name: str
    status: str
    row_count: int | None = None
    error_message: str | None = None


class SendMessageResponse(BaseModel):
    conversation_id: UUID
    user_message_id: UUID
    assistant_message_id: UUID
    agent_run_id: UUID
    response: str
    sql: str | None = None
    tool_summary: list[ToolSummary] = Field(default_factory=list)
