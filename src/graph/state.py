"""Shared state schema for the MediCore LangGraph pipeline."""
from typing import TypedDict, Optional


class MediCoreState(TypedDict):
    """State object passed between all LangGraph nodes.

    Attributes:
        user_query: Raw natural language question from user.
        intent: Classified intent — 'data_query' | 'ambiguous' | 'dangerous' | 'non_sql'.
        generated_sql: SQL string produced by SQL Generator agent.
        validation_result: Dict with keys 'valid' (bool) and 'reason' (str).
        query_results: List of dicts from DB execution.
        retry_count: Number of SQL generation retries attempted.
        chart_spec: Dict with keys 'type', 'x_col', 'y_col', 'title'.
        insight_summary: 2–3 sentence plain-English insight from results.
        error: Error message if pipeline fails.
        final_response: The last user-facing message to display.
        conversation_history: List of past (query, response) pairs for multi-turn memory.
        model_overrides: Optional dict with 'groq' and/or 'gemini' keys to override
            default models at runtime (set from the UI sidebar).
    """
    user_query: str
    intent: Optional[str]
    generated_sql: Optional[str]
    validation_result: Optional[dict]
    query_results: Optional[list]
    retry_count: int
    chart_spec: Optional[dict]
    insight_summary: Optional[str]
    error: Optional[str]
    final_response: Optional[str]
    conversation_history: list
    model_overrides: Optional[dict]

