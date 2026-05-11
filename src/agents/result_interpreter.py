"""
Result Interpreter Agent (Google Gemini 1.5 Flash).
Given query results, produces:
  - A chart specification dict (type, x_col, y_col, title)
  - A 2–3 sentence natural language insight summary
"""
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from src.config import Config

_llm = ChatGoogleGenerativeAI(
    model=Config.GEMINI_INTERPRETER_MODEL,
    google_api_key=Config.GOOGLE_API_KEY,
    temperature=0.3,
)


def _get_llm(state: dict) -> ChatGoogleGenerativeAI:
    """Return a Gemini LLM — uses model_overrides['gemini'] from state if set."""
    model = state.get("model_overrides", {}).get("gemini", Config.GEMINI_INTERPRETER_MODEL)
    if model == Config.GEMINI_INTERPRETER_MODEL:
        return _llm
    return ChatGoogleGenerativeAI(model=model, google_api_key=Config.GOOGLE_API_KEY, temperature=0.3)

_INTERPRET_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a hospital analytics insight generator.
Given a SQL query and its results, produce:
1. A chart specification JSON
2. A 2-3 sentence insight summary referencing specific numbers from the data

CHART SPEC FORMAT (return as valid JSON):
{{
  "type": "bar" | "line" | "pie",
  "x_col": "<column name for x axis or labels>",
  "y_col": "<column name for y axis or values>",
  "x_axis_label": "<human readable label for x axis>",
  "y_axis_label": "<human readable label for y axis>",
  "title": "<descriptive chart title>"
}}

If the data has a time/date column, prefer "line". 
If the data has proportions/percentages, prefer "pie".
Otherwise default to "bar".

If there are fewer than 2 columns, set type to "table".
CRITICAL: Do NOT wrap the JSON in markdown code blocks. Output raw JSON only.

After the JSON, write exactly this delimiter on its own line:
---INSIGHT---
Then write 2-3 sentences of insights citing specific numbers.

Original query: {user_query}"""),
    ("human", "Query results (first 20 rows):\n{results_preview}"),
])

def _make_chain(state: dict):
    return _INTERPRET_PROMPT | _get_llm(state) | StrOutputParser()


def interpret_results(state: dict) -> dict:
    """Generate chart spec and insight summary from query results.

    Args:
        state: MediCoreState dict with 'query_results' and 'user_query'.

    Returns:
        Updated state with 'chart_spec' and 'insight_summary'.
    """
    results = state.get("query_results", [])
    if not results:
        return {
            **state,
            "chart_spec": None,
            "insight_summary": "No results were returned for this query.",
            "final_response": "No data found matching your query.",
        }

    preview = json.dumps(results[:20], indent=2, default=str)
    try:
        response = _make_chain(state).invoke({
            "user_query": state["user_query"],
            "results_preview": preview,
        })

        parts = response.split("---INSIGHT---")
        chart_spec = None
        insight = "Results retrieved successfully."

        if len(parts) >= 1:
            raw_json = parts[0].strip()
            # Clean up markdown code blocks if present
            if raw_json.startswith("```"):
                raw_json = raw_json.strip("`").strip()
                if raw_json.lower().startswith("json"):
                    raw_json = raw_json[4:].strip()
            
            try:
                chart_spec = json.loads(raw_json)
            except json.JSONDecodeError:
                chart_spec = {"type": "table", "title": "Query Results"}

        if len(parts) >= 2:
            insight = parts[1].strip()

    except Exception as e:
        chart_spec = {"type": "table", "title": "Query Results"}
        insight = f"Results retrieved. Insight generation failed: {e}"

    return {
        **state,
        "chart_spec": chart_spec,
        "insight_summary": insight,
        "final_response": insight,
    }
