"""
Intent Router Agent (Groq llama-3.3-70b-versatile).
Classifies user queries into one of four intents:
  - data_query   : Answerable with a SQL SELECT
  - ambiguous    : Needs clarification before SQL generation
  - dangerous    : Explicitly requests data mutation/deletion
  - non_sql      : Greeting or off-topic question
"""
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from src.config import Config
from src.database.schema_loader import SCHEMA_CONTEXT
from src.utils.sql_safety import sanitise_user_input

_llm = ChatGroq(
    model=Config.GROQ_ROUTER_MODEL,
    api_key=Config.GROQ_API_KEY,
    temperature=0,
)


def _get_llm(state: dict) -> ChatGroq:
    """Return a Groq LLM — uses model_overrides['groq'] from state if set."""
    model = state.get("model_overrides", {}).get("groq", Config.GROQ_ROUTER_MODEL)
    if model == Config.GROQ_ROUTER_MODEL:
        return _llm
    return ChatGroq(model=model, api_key=Config.GROQ_API_KEY, temperature=0)

_INTENT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a hospital analytics routing agent. 
You have access to a 12-table PostgreSQL hospital CRM with these tables:
patients, doctors, specialties, appointments, admissions, diagnoses,
lab_orders, prescriptions, billing_invoices, payments, departments, staff.

Classify the user's query into EXACTLY ONE of these intents (return only the intent word):
- data_query    → Can be answered with a SQL SELECT query
- ambiguous     → Too vague to generate SQL; needs clarification  
- dangerous     → Attempts to mutate, delete, or drop data
- non_sql       → Greeting, off-topic, or non-database question

Previous conversation context:
{conversation_history}

Return ONLY the intent word. No explanation."""),
    ("human", "{user_query}"),
])

def _make_chain(state: dict):
    return _INTENT_PROMPT | _get_llm(state) | StrOutputParser()


def route_intent(state: dict) -> dict:
    """Sanitise user input then classify the query intent.

    Args:
        state: MediCoreState dict.

    Returns:
        Updated state with 'intent' field set.
    """
    raw_query = state["user_query"]

    # ── Security gate: prompt injection / input sanitation ───────────────────
    cleaned_query, is_safe, rejection_reason = sanitise_user_input(raw_query)
    if not is_safe:
        return {
            **state,
            "user_query": cleaned_query,
            "intent": "dangerous",
            "final_response": f"⚠️ Your request was blocked by the security filter. {rejection_reason}",
        }

    history_str = "\n".join(
        f"Q: {h['query']}\nA: {h['response']}"
        for h in state.get("conversation_history", [])[-3:]  # Last 3 turns
    )
    intent = _make_chain(state).invoke({
        "user_query": cleaned_query,
        "conversation_history": history_str or "None",
    }).strip().lower()

    valid_intents = {"data_query", "ambiguous", "dangerous", "non_sql"}
    if intent not in valid_intents:
        intent = "ambiguous"

    return {**state, "user_query": cleaned_query, "intent": intent}
