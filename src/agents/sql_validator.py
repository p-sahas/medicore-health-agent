"""
SQL Validator Agent (Groq mixtral-8x7b-32768).
Two-stage validation:
  1. Rule-based safety check (dangerous keywords, table whitelist)
  2. LLM-based schema alignment check
"""
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from src.config import Config
from src.database.schema_loader import SCHEMA_CONTEXT
from src.utils.sql_safety import validate_sql

_llm = ChatGroq(
    model=Config.GROQ_VALIDATOR_MODEL,
    api_key=Config.GROQ_API_KEY,
    temperature=0,
)


def _get_llm(state: dict) -> ChatGroq:
    """Return a Groq LLM — uses model_overrides['groq'] from state if set."""
    model = state.get("model_overrides", {}).get("groq", Config.GROQ_VALIDATOR_MODEL)
    if model == Config.GROQ_VALIDATOR_MODEL:
        return _llm
    return ChatGroq(model=model, api_key=Config.GROQ_API_KEY, temperature=0)

_SCHEMA_CHECK_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a SQL schema validator for a PostgreSQL hospital database.
Given the database schema and a SQL query, check:
1. All referenced column names exist in their respective tables.
2. JOIN conditions use correct foreign key relationships.
3. Aggregate functions are used correctly with GROUP BY.

DATABASE SCHEMA:
{schema}

Respond in this exact format:
VALID: <yes|no>
REASON: <one sentence explanation>"""),
    ("human", "SQL to validate:\n{sql}"),
])

def _make_chain(state: dict):
    return _SCHEMA_CHECK_PROMPT | _get_llm(state) | StrOutputParser()


def validate_sql_node(state: dict) -> dict:
    """Run safety + schema validation on generated SQL.

    Args:
        state: MediCoreState dict with 'generated_sql'.

    Returns:
        Updated state with 'validation_result' dict.
    """
    sql = state.get("generated_sql", "")

    # Stage 1: Rule-based safety check
    is_safe, safety_reason = validate_sql(sql)
    if not is_safe:
        return {
            **state,
            "validation_result": {"valid": False, "reason": safety_reason},
            "error": safety_reason,
        }

    # Stage 2: LLM schema alignment check
    try:
        response = _make_chain(state).invoke({"schema": SCHEMA_CONTEXT, "sql": sql})
        valid_line = [l for l in response.splitlines() if l.startswith("VALID:")]
        reason_line = [l for l in response.splitlines() if l.startswith("REASON:")]
        is_valid = "yes" in (valid_line[0] if valid_line else "").lower()
        reason = reason_line[0].replace("REASON:", "").strip() if reason_line else "Schema check passed."
    except Exception as e:
        is_valid, reason = True, f"Schema check skipped: {e}"

    return {
        **state,
        "validation_result": {"valid": is_valid, "reason": reason},
        "error": None if is_valid else reason,
    }
