from uuid import UUID

from backend.app.agent.graph import build_agent_graph
from backend.app.db.session import retail_engine
from backend.app.observability.logging import agent_run_id_ctx, conversation_id_ctx
from backend.app.observability.mlflow_tracing import trace_span


class AgentService:
    def __init__(self):
        self.graph = build_agent_graph(retail_engine)

    def run(
        self,
        conversation_id: UUID,
        user_message: str,
        messages: list[dict],
        request_id: str,
        agent_run_id: UUID,
    ) -> dict:
        conversation_token = conversation_id_ctx.set(str(conversation_id))
        run_token = agent_run_id_ctx.set(str(agent_run_id))
        try:
            with trace_span(
                "agent.run",
                request_id=request_id,
                conversation_id=str(conversation_id),
                agent_run_id=str(agent_run_id),
            ):
                return self.graph.invoke(
                    {
                        "conversation_id": str(conversation_id),
                        "user_message": user_message,
                        "messages": messages,
                        "request_id": request_id,
                        "agent_run_id": str(agent_run_id),
                        "tool_errors": [],
                        "tool_summary": [],
                    }
                )
        finally:
            conversation_id_ctx.reset(conversation_token)
            agent_run_id_ctx.reset(run_token)
