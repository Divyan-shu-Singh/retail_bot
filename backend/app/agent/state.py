from typing import Literal, TypedDict


class AgentState(TypedDict, total=False):
    conversation_id: str
    user_message: str
    messages: list[dict]
    retail_schema_context: str | None
    intent: Literal["analytics", "clarification", "general"]
    generated_sql: str | None
    validated_sql: str | None
    query_result: list[dict] | None
    tool_errors: list[dict]
    final_response: str | None
    request_id: str
    agent_run_id: str
    tool_summary: list[dict]
