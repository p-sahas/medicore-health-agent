"""Executes validated SQL and stores results in state."""
from src.database.connection import execute_query


def execute_sql_node(state: dict) -> dict:
    """Execute the validated SQL query against the database.

    Args:
        state: MediCoreState dict with 'generated_sql'.

    Returns:
        Updated state with 'query_results' or 'error'.
    """
    sql = state.get("generated_sql", "")
    try:
        results = execute_query(sql)
        return {**state, "query_results": results, "error": None}
    except Exception as e:
        return {**state, "query_results": [], "error": f"Execution error: {str(e)}"}
