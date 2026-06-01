from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.db.repositories import AgentRunRepository, ConversationRepository
from backend.app.memory.conversation_memory import load_recent_messages
from backend.app.observability.mlflow_tracing import trace_span
from backend.app.services.agent_service import AgentService


class ConversationService:
    def __init__(self, db: Session):
        self.conversations = ConversationRepository(db)
        self.agent_runs = AgentRunRepository(db)
        self.agent_service = AgentService()

    def create_conversation(self, title: str | None = None):
        return self.conversations.create_conversation(title)

    def list_conversations(self):
        return self.conversations.list_conversations()

    def get_conversation(self, conversation_id: UUID):
        conversation = self.conversations.get_conversation(conversation_id)
        if not conversation:
            return None, []
        return conversation, self.conversations.get_messages(conversation_id)

    def send_message(self, conversation_id: UUID, message: str, request_id: str) -> dict:
        conversation = self.conversations.get_conversation(conversation_id)
        if not conversation:
            raise ValueError("Conversation not found.")

        user_message = self.conversations.add_message(conversation_id, "user", message)
        run = self.agent_runs.create_run(conversation_id, request_id, user_message.id)

        with trace_span("conversation.load_memory", request_id=request_id, conversation_id=str(conversation_id)):
            history = load_recent_messages(self.conversations, conversation_id)

        state = self.agent_service.run(conversation_id, message, history, request_id, run.id)
        assistant_content = state.get("final_response") or "I could not generate a response."
        assistant_message = self.conversations.add_message(
            conversation_id,
            "assistant",
            assistant_content,
            metadata={"sql": state.get("validated_sql") or state.get("generated_sql")},
        )

        for item in state.get("tool_summary", []):
            self.agent_runs.add_tool_execution(
                agent_run_id=run.id,
                tool_name=item.get("tool_name", "unknown"),
                input_summary={},
                output_summary={"row_count": item.get("row_count")},
                status=item.get("status", "success"),
                error_message=item.get("error_message"),
            )

        status = "error" if state.get("tool_errors") else "success"
        self.agent_runs.finish_run(
            run.id,
            status=status,
            assistant_message_id=assistant_message.id,
            error_message=(state.get("tool_errors") or [{}])[-1].get("error_message"),
            metadata={
                "route": state.get("intent"),
                "sql_validated": bool(state.get("validated_sql")),
                "row_count": len(state.get("query_result") or []),
            },
        )
        return {
            "conversation_id": conversation_id,
            "user_message_id": user_message.id,
            "assistant_message_id": assistant_message.id,
            "agent_run_id": run.id,
            "response": assistant_content,
            "sql": state.get("validated_sql") or state.get("generated_sql"),
            "tool_summary": state.get("tool_summary", []),
        }
