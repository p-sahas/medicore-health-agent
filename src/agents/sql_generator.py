"""
SQL Generator Agent (Google Gemini 1.5 Pro).
Generates safe, schema-aware PostgreSQL SELECT queries from natural language.
Includes schema context, sample data, and explicit SQL rules.
"""
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import re
from src.config import Config
from src.database.schema_loader import SCHEMA_CONTEXT

_llm = ChatGoogleGenerativeAI(
    model=Config.GEMINI_GENERATOR_MODEL,
    google_api_key=Config.GOOGLE_API_KEY,
    temperature=0,
)


def _get_llm(state: dict) -> ChatGoogleGenerativeAI:
    """Return a Gemini LLM — uses model_overrides['gemini'] from state if set."""
    model = state.get("model_overrides", {}).get("gemini", Config.GEMINI_GENERATOR_MODEL)
    if model == Config.GEMINI_GENERATOR_MODEL:
        return _llm
    return ChatGoogleGenerativeAI(model=model, google_api_key=Config.GOOGLE_API_KEY, temperature=0)

_SQL_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert PostgreSQL query generator for a hospital CRM.

DATABASE SCHEMA:
{schema}

STRICT RULES:
1. Generate ONLY SELECT statements — no INSERT, UPDATE, DELETE, DROP, TRUNCATE, ALTER.
2. Always qualify column names with table aliases when joining.
3. Use LIMIT 100 unless the query explicitly asks for all records.
4. Use proper PostgreSQL syntax (DATE functions, ILIKE for case-insensitive search, etc.).
5. Never expose internal IDs as the only output — always join to get meaningful names.
6. Return ONLY the raw SQL query — no markdown fences, no explanation, no semicolons at end.

Previous conversation:
{conversation_history}

If the query failed previously, here is the error to fix:
{previous_error}"""),
    ("human", "Natural language query: {user_query}"),
])

def _make_chain(state: dict):
    return _SQL_PROMPT | _get_llm(state) | StrOutputParser()


def _strip_markdown(sql: str) -> str:
    """Remove ```sql ... ``` fences if present."""
    return re.sub(r"```(?:sql)?|```", "", sql).strip()


def generate_sql(state: dict) -> dict:
    """Generate a SQL SELECT query from the user's natural language input.

    Args:
        state: MediCoreState dict.

    Returns:
        Updated state with 'generated_sql' field set.
    """
    history_str = "\n".join(
        f"Q: {h['query']}\nA: {h['response']}"
        for h in state.get("conversation_history", [])[-3:]
    )
    raw_sql = _make_chain(state).invoke({
        "schema": SCHEMA_CONTEXT,
        "user_query": state["user_query"],
        "conversation_history": history_str or "None",
        "previous_error": state.get("error") or "None",
    })
    sql = _strip_markdown(raw_sql)
    return {**state, "generated_sql": sql}
