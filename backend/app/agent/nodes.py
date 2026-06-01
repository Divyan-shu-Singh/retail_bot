import logging

from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy.engine import Engine

from backend.app.agent.prompts import RESPONSE_SYSTEM_PROMPT
from backend.app.agent.state import AgentState
from backend.app.config import get_settings
from backend.app.observability.mlflow_tracing import trace_span
from backend.app.tools.schema_tool import get_schema_context
from backend.app.tools.sql_execution_tool import execute_sql
from backend.app.tools.sql_generation_tool import generate_sql
from backend.app.tools.sql_validation_tool import validate_sql


logger = logging.getLogger(__name__)


ANALYTICS_TERMS = {
    "sales",
    "revenue",
    "product",
    "products",
    "region",
    "regions",
    "customer",
    "customers",
    "segment",
    "trend",
    "monthly",
    "category",
    "categories",
    "selling",
    "purchased",
    "compare",
    "highest",
    "top",
    "declining",
}


def router_node(state: AgentState) -> AgentState:
    with trace_span("agent.router", request_id=state.get("request_id")):
        question = state["user_message"].lower()
        if len(question.split()) < 3 and any(word in question for word in {"it", "that", "them"}):
            intent = "clarification"
        elif any(term in question for term in ANALYTICS_TERMS):
            intent = "analytics"
        else:
            intent = "general"
        logger.info("Agent route selected", extra={"event": "agent_route_selected", "intent": intent})
        return {"intent": intent}


def make_schema_context_node(engine: Engine):
    def schema_context_node(state: AgentState) -> AgentState:
        with trace_span("tool.get_schema_context", request_id=state.get("request_id")):
            schema_context = get_schema_context(engine)
            summary = {"tool_name": "get_schema_context", "status": "success", "row_count": None}
            return {"retail_schema_context": schema_context, "tool_summary": state.get("tool_summary", []) + [summary]}

    return schema_context_node


def sql_generation_node(state: AgentState) -> AgentState:
    with trace_span("agent.sql_generation", request_id=state.get("request_id")):
        sql = generate_sql(
            question=state["user_message"],
            messages=state.get("messages", []),
            schema_context=state.get("retail_schema_context") or "",
        )
        logger.info("SQL generated", extra={"event": "sql_generated"})
        return {"generated_sql": sql}


def sql_validation_node(state: AgentState) -> AgentState:
    with trace_span("agent.sql_validation", request_id=state.get("request_id")):
        is_valid, validated_sql, error = validate_sql(state.get("generated_sql") or "")
        if not is_valid:
            tool_errors = state.get("tool_errors", []) + [{"tool_name": "validate_sql", "error_message": error}]
            summary = {"tool_name": "validate_sql", "status": "blocked", "row_count": None, "error_message": error}
            logger.warning("SQL validation blocked query", extra={"event": "sql_validation_blocked", "error_message": error})
            return {
                "validated_sql": None,
                "tool_errors": tool_errors,
                "tool_summary": state.get("tool_summary", []) + [summary],
            }
        summary = {"tool_name": "validate_sql", "status": "success", "row_count": None}
        return {"validated_sql": validated_sql, "tool_summary": state.get("tool_summary", []) + [summary]}


def make_sql_execution_node(engine: Engine):
    def sql_execution_node(state: AgentState) -> AgentState:
        with trace_span("tool.execute_sql", request_id=state.get("request_id")):
            try:
                rows = execute_sql(engine, state["validated_sql"] or "")
                summary = {"tool_name": "execute_sql", "status": "success", "row_count": len(rows)}
                logger.info(
                    "SQL execution completed",
                    extra={"event": "tool_execution_completed", "tool_name": "execute_sql", "row_count": len(rows)},
                )
                return {"query_result": rows, "tool_summary": state.get("tool_summary", []) + [summary]}
            except Exception as exc:
                error = str(exc)
                tool_errors = state.get("tool_errors", []) + [{"tool_name": "execute_sql", "error_message": error}]
                summary = {"tool_name": "execute_sql", "status": "error", "row_count": None, "error_message": error}
                logger.exception("SQL execution failed", extra={"event": "tool_execution_failed"})
                return {"query_result": None, "tool_errors": tool_errors, "tool_summary": state.get("tool_summary", []) + [summary]}

    return sql_execution_node


def response_generation_node(state: AgentState) -> AgentState:
    with trace_span("agent.response_generation", request_id=state.get("request_id")):
        result = state.get("query_result")
        if state.get("intent") == "general":
            return {
                "final_response": (
                    "I can help analyze retail sales, customers, products, regions, trends, and related metrics. "
                    "Ask me a retail analytics question to get started."
                )
            }
        if state.get("intent") == "clarification":
            return {"final_response": "Can you clarify which previous result or metric you want me to analyze?"}
        if not result:
            return {"final_response": "I could not find matching rows for that question, or the query returned no results."}

        settings = get_settings()
        if settings.model_provider.lower() == "groq" and settings.groq_api_key:
            try:
                from langchain_groq import ChatGroq

                llm = ChatGroq(model=settings.model_name, api_key=settings.groq_api_key, temperature=0)
                prompt = (
                    f"Question: {state['user_message']}\n"
                    f"SQL: {state.get('validated_sql')}\n"
                    f"Rows: {result[:20]}\n\n"
                    "Write a concise answer with the main insight."
                )
                response = llm.invoke([SystemMessage(content=RESPONSE_SYSTEM_PROMPT), HumanMessage(content=prompt)])
                return {"final_response": str(response.content)}
            except Exception:
                logger.exception("LLM response generation failed; using fallback summary", extra={"event": "llm_response_failed"})

        preview = result[:5]
        return {
            "final_response": (
                f"I found {len(result)} result row(s). Top rows: {preview}. "
                "Configure GROQ_API_KEY for a more polished natural-language summary."
            )
        }


def error_response_node(state: AgentState) -> AgentState:
    errors = state.get("tool_errors", [])
    message = errors[-1]["error_message"] if errors else "Unknown agent error."
    return {"final_response": f"I could not complete that analysis safely: {message}"}


def route_after_router(state: AgentState) -> str:
    return "schema_context" if state.get("intent") == "analytics" else "response_generation"


def route_after_validation(state: AgentState) -> str:
    return "sql_execution" if state.get("validated_sql") else "error_response"


def route_after_execution(state: AgentState) -> str:
    return "error_response" if state.get("tool_errors") else "response_generation"
