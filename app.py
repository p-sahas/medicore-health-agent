"""
MediCore Streamlit Chat Application.
Provides a natural language interface to the MediCore NL2SQL pipeline.
Run with: streamlit run app.py
"""
import streamlit as st
import pandas as pd
from src.graph.pipeline import run_pipeline
from src.dashboard.charts import render_chart

st.set_page_config(page_title="MediCore NL2SQL", layout="wide", page_icon="🤖")
st.title(" MediCore — Hospital Analytics Assistant")
st.caption("Ask questions about patients, appointments, revenue, diagnoses, and more.")

# ── Session state init ───────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "conversation_history" not in st.session_state:
    st.session_state.conversation_history = []

# ── Chat history display ─────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "chart" in msg and msg["chart"]:
            st.plotly_chart(msg["chart"], use_container_width=True)
        if "table" in msg and msg["table"]:
            st.dataframe(pd.DataFrame(msg["table"]), use_container_width=True)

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
            )

        response_text = result.get("final_response", "I could not process that query.")
        st.markdown(response_text)

        # Render chart if available
        chart_fig = None
        if result.get("chart_spec") and result.get("query_results"):
            chart_fig = render_chart(result["query_results"], result["chart_spec"])
            if chart_fig:
                st.plotly_chart(chart_fig, use_container_width=True)

        # Show raw data table
        query_results = result.get("query_results")
        if query_results:
            with st.expander(" Raw Data"):
                st.dataframe(pd.DataFrame(query_results), use_container_width=True)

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
