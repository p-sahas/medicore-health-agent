"""
Fallback Agent (Groq llama-3.1-8b-instant).
Handles queries that fail all 3 retry attempts.
Returns a friendly, actionable clarification message.
"""
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from src.config import Config

_llm = ChatGroq(
    model=Config.GROQ_FALLBACK_MODEL,
    api_key=Config.GROQ_API_KEY,
    temperature=0.5,
)

_FALLBACK_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a helpful hospital analytics assistant.
A user asked a question that the system could not process after 3 attempts.
Write a short, friendly message (2-3 sentences) that:
1. Acknowledges the system could not answer this specific query.
2. Explains in simple terms why (e.g., too vague, data not available, unsupported operation).
3. Suggests a rephrased or simpler alternative question they could try.
Do NOT mention SQL, databases, or technical terms."""),
    ("human", "Failed query: {user_query}\nError details: {error}"),
])

_fallback_chain = _FALLBACK_PROMPT | _llm | StrOutputParser()


def fallback_response(state: dict) -> dict:
    """Generate a user-friendly fallback message when all retries fail.

    Args:
        state: MediCoreState dict with 'user_query' and 'error'.

    Returns:
        Updated state with 'final_response' set to a friendly message.
    """
    message = _fallback_chain.invoke({
        "user_query": state.get("user_query", ""),
        "error": state.get("error", "Unknown error"),
    })
    return {**state, "final_response": message}
