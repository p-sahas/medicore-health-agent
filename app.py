"""
MediCore Streamlit Chat Application.
Provides a natural language interface to the MediCore NL2SQL pipeline.
Run with: streamlit run app.py
"""
import yaml
from pathlib import Path
import streamlit as st
import pandas as pd
from groq import AuthenticationError as GroqAuthError, RateLimitError as GroqRateLimitError
from src.graph.pipeline import run_pipeline
from src.dashboard.charts import render_chart
from src.config import Config

st.set_page_config(page_title="MediCore NL2SQL", layout="wide", page_icon="🤖")

# ── Load models.yaml for the sidebar ────────────────────────────────────────
_MODELS_PATH = Path(__file__).parent / "config" / "models.yaml"
with open(_MODELS_PATH) as _f:
    _MODELS = yaml.safe_load(_f)

_GROQ_MODELS   = list(_MODELS["groq"]["chat"].values())    # [general, strong, reason]
_GOOGLE_MODELS = list(_MODELS["google"]["chat"].values())  # [general, strong, reason]

# ── Sidebar — LLM Configuration ──────────────────────────────────────────────
with st.sidebar:
    st.header(" LLM Configuration")
    st.caption("Override the default models for this session.")

    st.subheader(" Groq (Router · Validator · Fallback)")
    groq_model = st.selectbox(
        "Groq model",
        options=_GROQ_MODELS,
        index=_GROQ_MODELS.index(Config.GROQ_ROUTER_MODEL)
              if Config.GROQ_ROUTER_MODEL in _GROQ_MODELS else 0,
        key="groq_model_select",
        label_visibility="collapsed",
    )

    st.subheader(" Google Gemini (SQL Gen · Interpreter)")
    gemini_model = st.selectbox(
        "Gemini model",
        options=_GOOGLE_MODELS,
        index=_GOOGLE_MODELS.index(Config.GEMINI_GENERATOR_MODEL)
              if Config.GEMINI_GENERATOR_MODEL in _GOOGLE_MODELS else 0,
        key="gemini_model_select",
        label_visibility="collapsed",
    )

    st.divider()
    st.caption("**Active models**")
    st.info(f"Groq: `{groq_model}`\nGemini: `{gemini_model}`")

    if st.button(" Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.conversation_history = []
        st.rerun()

# ── Session state init ───────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []

# ── Page header ──────────────────────────────────────────────────────────────
st.title(" MediCore - Hospital Analytics Assistant")
st.caption("Ask questions about patients, appointments, revenue, diagnoses, and more.")

# ── Chat history display ─────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if "chart" in msg and msg["chart"]:
            st.plotly_chart(msg["chart"], use_container_width=True)
        st.markdown(msg["content"])
        if "sql" in msg and msg["sql"]:
            with st.expander("🗄️ SQL Query Used"):
                st.code(msg["sql"], language="sql")
        if "table" in msg and msg["table"]:
            with st.expander("📋 Raw Data"):
                st.dataframe(pd.DataFrame(msg["table"]), use_container_width=True)


def _classify_error(e: Exception) -> tuple[str, str]:
    """Return (title, detail) for a user-friendly error message."""
    err_str = str(e)
    cls = type(e).__name__

    # Groq-specific typed exceptions
    if isinstance(e, GroqAuthError) or "401" in err_str or "expired_api_key" in err_str or "Invalid API Key" in err_str:
        return (
            "🔑 Groq Authentication Error",
            f"Your Groq API key is invalid or has expired. "
            f"Please update `GROQ_API_KEY` in your `.env` file and restart the app.\n\n`{cls}: {err_str[:300]}`",
        )
    if isinstance(e, GroqRateLimitError) or "429" in err_str or "RateLimit" in cls:
        return (
            "⏳ Rate Limit Exceeded",
            f"Too many requests to the Groq API. Please wait a moment and try again.\n\n`{cls}: {err_str[:300]}`",
        )
    # Google / Gemini auth
    if "google" in err_str.lower() and ("403" in err_str or "401" in err_str or "API_KEY_INVALID" in err_str):
        return (
            "🔑 Google API Error",
            f"Your Google API key is invalid or missing quota. "
            f"Please update `GOOGLE_API_KEY` in your `.env` file.\n\n`{cls}: {err_str[:300]}`",
        )
    # Database connection
    if "psycopg" in err_str.lower() or "connection" in err_str.lower() or "OperationalError" in cls:
        return (
            "🗄️ Database Connection Error",
            f"Could not connect to the PostgreSQL database. "
            f"Make sure the database container is running (`make up`).\n\n`{cls}: {err_str[:300]}`",
        )
    # Generic fallback
    return (
        "❌ Pipeline Error",
        f"An unexpected error occurred while processing your query.\n\n`{cls}: {err_str[:300]}`",
    )


# ── User input ───────────────────────────────────────────────────────────────
if prompt := st.chat_input("e.g. What are the top 5 revenue-generating departments?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            pipeline_error: Exception | None = None
            result: dict = {}
            try:
                result = run_pipeline(
                    user_query=prompt,
                    conversation_history=st.session_state.conversation_history,
                    model_overrides={"groq": groq_model, "gemini": gemini_model},
                )
            except Exception as exc:
                pipeline_error = exc

        # ── Show error and stop rendering if pipeline failed ─────────────────
        if pipeline_error is not None:
            title, detail = _classify_error(pipeline_error)
            st.error(f"**{title}**\n\n{detail}")
            # Record the error turn in history so the chat stays consistent
            error_text = f"Sorry, I couldn't process that query. {title}."
            st.session_state.conversation_history.append({"query": prompt, "response": error_text})
            st.session_state.messages.append({"role": "assistant", "content": error_text})
            st.stop()

        # ── Render chart ─────────────────────────────────────────────────────
        chart_fig = None
        if result.get("chart_spec") and result.get("query_results"):
            chart_fig = render_chart(result["query_results"], result["chart_spec"])
            if chart_fig:
                st.plotly_chart(chart_fig, use_container_width=True)

        # ── Insight Summary ──────────────────────────────────────────────────
        response_text = result.get("final_response", "I could not process that query.")
        st.markdown(response_text)

        # ── SQL Query (always visible, not just in expander) ─────────────────
        generated_sql = result.get("generated_sql")
        if generated_sql:
            with st.expander("🗄️ SQL Query Used", expanded=True):
                st.code(generated_sql, language="sql")

        # ── Raw Data table ───────────────────────────────────────────────────
        query_results = result.get("query_results")
        if query_results:
            with st.expander("📋 Raw Data"):
                st.dataframe(pd.DataFrame(query_results), use_container_width=True)

    # ── Update history ───────────────────────────────────────────────────────
    st.session_state.conversation_history.append({"query": prompt, "response": response_text})
    st.session_state.conversation_history = st.session_state.conversation_history[-10:]

    st.session_state.messages.append({
        "role": "assistant",
        "content": response_text,
        "chart": chart_fig,
        "sql": generated_sql,
        "table": query_results,
    })
