from langgraph.graph import END, START, StateGraph
from sqlalchemy.engine import Engine

from backend.app.agent.nodes import (
    error_response_node,
    make_schema_context_node,
    make_sql_execution_node,
    response_generation_node,
    route_after_execution,
    route_after_router,
    route_after_validation,
    router_node,
    sql_generation_node,
    sql_validation_node,
)
from backend.app.agent.state import AgentState


def build_agent_graph(retail_engine: Engine):
    graph = StateGraph(AgentState)
    graph.add_node("router", router_node)
    graph.add_node("schema_context", make_schema_context_node(retail_engine))
    graph.add_node("sql_generation", sql_generation_node)
    graph.add_node("sql_validation", sql_validation_node)
    graph.add_node("sql_execution", make_sql_execution_node(retail_engine))
    graph.add_node("response_generation", response_generation_node)
    graph.add_node("error_response", error_response_node)

    graph.add_edge(START, "router")
    graph.add_conditional_edges(
        "router",
        route_after_router,
        {"schema_context": "schema_context", "response_generation": "response_generation"},
    )
    graph.add_edge("schema_context", "sql_generation")
    graph.add_edge("sql_generation", "sql_validation")
    graph.add_conditional_edges(
        "sql_validation",
        route_after_validation,
        {"sql_execution": "sql_execution", "error_response": "error_response"},
    )
    graph.add_conditional_edges(
        "sql_execution",
        route_after_execution,
        {"response_generation": "response_generation", "error_response": "error_response"},
    )
    graph.add_edge("response_generation", END)
    graph.add_edge("error_response", END)
    return graph.compile()
