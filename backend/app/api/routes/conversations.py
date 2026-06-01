from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request

from backend.app.api.dependencies import get_conversation_service
from backend.app.api.schemas import (
    ConversationResponse,
    ConversationSummary,
    CreateConversationRequest,
    CreateConversationResponse,
    ListConversationsResponse,
    MessageResponse,
    SendMessageRequest,
    SendMessageResponse,
)
from backend.app.services.conversation_service import ConversationService


router = APIRouter(prefix="/conversations", tags=["conversations"])
ConversationSvc = Annotated[ConversationService, Depends(get_conversation_service)]


def _summary(conversation) -> ConversationSummary:
    return ConversationSummary(
        conversation_id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
    )


def _message(message) -> MessageResponse:
    return MessageResponse(
        id=message.id,
        role=message.role,
        content=message.content,
        created_at=message.created_at,
        metadata=message.metadata_,
    )


@router.post("", response_model=CreateConversationResponse)
def create_conversation(payload: CreateConversationRequest, service: ConversationSvc) -> CreateConversationResponse:
    conversation = service.create_conversation(payload.title)
    return CreateConversationResponse(**_summary(conversation).model_dump())


@router.get("", response_model=ListConversationsResponse)
def list_conversations(service: ConversationSvc) -> ListConversationsResponse:
    return ListConversationsResponse(conversations=[_summary(item) for item in service.list_conversations()])


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: UUID, service: ConversationSvc) -> ConversationResponse:
    conversation, messages = service.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return ConversationResponse(
        conversation_id=conversation.id,
        title=conversation.title,
        messages=[_message(message) for message in messages],
    )


@router.post("/{conversation_id}/messages", response_model=SendMessageResponse)
def send_message(
    conversation_id: UUID,
    payload: SendMessageRequest,
    request: Request,
    service: ConversationSvc,
) -> SendMessageResponse:
    request_id = getattr(request.state, "request_id", None) or "unknown"
    try:
        result = service.send_message(conversation_id, payload.message, request_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return SendMessageResponse(**result)
