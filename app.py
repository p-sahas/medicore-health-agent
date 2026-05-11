"""
MediCore Streamlit Chat Application.
Provides a natural language interface to the MediCore NL2SQL pipeline.
Run with: streamlit run app.py
"""
import yaml
from pathlib import Path
import streamlit as st
import pandas as pd
from src.graph.pipeline import run_pipeline
from src.dashboard.charts import render_chart
from src.config import Config

st.set_page_config(page_title="MediCore NL2SQL", layout="wide", page_icon="🤖")

# ── Load models.yaml for the sidebar ────────────────────────────────────────
_MODELS_PATH = Path(__file__).parent / "config" / "models.yaml"
with open(_MODELS_PATH) as _f:
    _MODELS = yaml.safe_load(_f)

_GROQ_MODELS = list(_MODELS["groq"]["chat"].values())   # [general, strong, reason]
_GOOGLE_MODELS = list(_MODELS["google"]["chat"].values()) # [general, strong, reason]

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
            st.plotly_chart(msg["chart"], width="stretch")
        st.markdown(msg["content"])
        if "table" in msg and msg["table"]:
            st.dataframe(pd.DataFrame(msg["table"]), width="stretch")

# ── User input ───────────────────────────────────────────────────────────────
if prompt := st.chat_input("e.g. What are the top 5 revenue-generating departments?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = run_pipeline(
                user_query=prompt,
                conversation_history=st.session_state.conversation_history,
                model_overrides={"groq": groq_model, "gemini": gemini_model},
            )

        # Render chart if available
        chart_fig = None
        if result.get("chart_spec") and result.get("query_results"):
            chart_fig = render_chart(result["query_results"], result["chart_spec"])
            if chart_fig:
                st.plotly_chart(chart_fig, width="stretch")

        # Insight Summary (printed after the chart to match rubric)
        response_text = result.get("final_response", "I could not process that query.")
        st.markdown(response_text)

        # Show raw data table
        query_results = result.get("query_results")
        if query_results:
            with st.expander(" Raw Data"):
                st.dataframe(pd.DataFrame(query_results), width="stretch")

        # Show generated SQL
        if result.get("generated_sql"):
            with st.expander(" Generated SQL"):
                st.code(result["generated_sql"], language="sql")

    # Update conversation history (keep last 10 turns)
    st.session_state.conversation_history.append({
        "query": prompt,
        "response": response_text,
    })
    st.session_state.conversation_history = st.session_state.conversation_history[-10:]

    st.session_state.messages.append({
        "role": "assistant",
        "content": response_text,
        "chart": chart_fig,
        "table": query_results,
    })

