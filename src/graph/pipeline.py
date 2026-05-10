"""
MediCore LangGraph pipeline.
Flow: intent_router → [sql_generator → sql_validator → executor → interpreter] | [fallback]
Retry logic: up to MAX_RETRIES on validation or execution failure.
LangFuse traces every node via CallbackHandler.
"""
from langgraph.graph import StateGraph, END
from src.graph.state import MediCoreState
from src.agents.intent_router import route_intent
from src.agents.sql_generator import generate_sql
from src.agents.sql_validator import validate_sql_node
from src.agents.sql_executor import execute_sql_node
from src.agents.result_interpreter import interpret_results
from src.agents.fallback_agent import fallback_response
from src.config import Config


# ── Conditional edge functions ──────────────────────────────────────────────

def route_after_intent(state: MediCoreState) -> str:
    """Route after intent classification."""
    intent = state.get("intent", "ambiguous")
    if intent == "data_query":
        return "sql_generator"
    elif intent == "dangerous":
        return "blocked"
    else:
        return "fallback"


def route_after_validation(state: MediCoreState) -> str:
    """Route after SQL validation — retry if invalid, proceed if valid."""
    result = state.get("validation_result", {})
    retry_count = state.get("retry_count", 0)

    if result.get("valid"):
        return "sql_executor"
    elif retry_count < Config.MAX_RETRIES:
        return "sql_generator"  # Retry with error context
    else:
        return "fallback"


def route_after_execution(state: MediCoreState) -> str:
    """Route after SQL execution — retry on error, interpret on success."""
    retry_count = state.get("retry_count", 0)
    if state.get("error") and retry_count < Config.MAX_RETRIES:
        return "sql_generator"
    elif state.get("error"):
        return "fallback"
    else:
        return "result_interpreter"


# ── Node wrappers that increment retry_count ──────────────────────────────

def sql_generator_node(state: MediCoreState) -> MediCoreState:
    """Wrap generate_sql to increment retry counter on each call."""
    updated = generate_sql(state)
    return {**updated, "retry_count": state.get("retry_count", 0) + 1}


def blocked_node(state: MediCoreState) -> MediCoreState:
    """Return a blocked message for dangerous queries."""
    return {
        **state,
        "final_response": (
            "⚠️ This request attempts to modify or delete hospital data, "
            "which is not permitted. Only read queries are supported."
        ),
    }


def ambiguous_node(state: MediCoreState) -> MediCoreState:
    """Return a clarification request for ambiguous queries."""
    return {
        **state,
        "final_response": (
            "Your question is a bit broad. Could you specify: "
            "a time period, a department, a doctor name, or a specific metric you're looking for?"
        ),
    }


# ── Build the graph ──────────────────────────────────────────────────────────

def build_pipeline() -> StateGraph:
    """Construct and compile the MediCore LangGraph StateGraph."""
    graph = StateGraph(MediCoreState)

    # Add nodes
    graph.add_node("intent_router", route_intent)
    graph.add_node("sql_generator", sql_generator_node)
    graph.add_node("sql_validator", validate_sql_node)
    graph.add_node("sql_executor", execute_sql_node)
    graph.add_node("result_interpreter", interpret_results)
    graph.add_node("fallback", fallback_response)
    graph.add_node("blocked", blocked_node)
    graph.add_node("ambiguous", ambiguous_node)

    # Entry point
    graph.set_entry_point("intent_router")

    # Conditional edges
    graph.add_conditional_edges("intent_router", route_after_intent, {
        "sql_generator": "sql_generator",
        "fallback": "ambiguous",
        "blocked": "blocked",
    })
    graph.add_edge("sql_generator", "sql_validator")
    graph.add_conditional_edges("sql_validator", route_after_validation, {
        "sql_executor": "sql_executor",
        "sql_generator": "sql_generator",
        "fallback": "fallback",
    })
    graph.add_conditional_edges("sql_executor", route_after_execution, {
        "result_interpreter": "result_interpreter",
        "sql_generator": "sql_generator",
        "fallback": "fallback",
    })
    graph.add_edge("result_interpreter", END)
    graph.add_edge("fallback", END)
    graph.add_edge("blocked", END)
    graph.add_edge("ambiguous", END)

    return graph.compile()


# Singleton compiled pipeline
pipeline = build_pipeline()


def run_pipeline(
    user_query: str,
    conversation_history: list = None,
    model_overrides: dict = None,
) -> MediCoreState:
    """Run the full MediCore pipeline for a user query.

    Args:
        user_query: Natural language question.
        conversation_history: List of past {query, response} dicts.
        model_overrides: Optional dict with keys 'groq' and/or 'gemini' to
            override the default models at runtime (e.g. from the UI sidebar).

    Returns:
        Final MediCoreState after pipeline completion.
    """
    from src.observability.langfuse_setup import get_langfuse_handler
    from langfuse import propagate_attributes

    lf_handler = get_langfuse_handler()

    initial_state: MediCoreState = {
        "user_query": user_query,
        "intent": None,
        "generated_sql": None,
        "validation_result": None,
        "query_results": None,
        "retry_count": 0,
        "chart_spec": None,
        "insight_summary": None,
        "error": None,
        "final_response": None,
        "conversation_history": conversation_history or [],
        "model_overrides": model_overrides or {},
    }

    with propagate_attributes(trace_name=f"medicore:{user_query[:40]}", user_id="medicore-user"):
        result = pipeline.invoke(
            initial_state,
            config={"callbacks": [lf_handler]},
        )
    return result

