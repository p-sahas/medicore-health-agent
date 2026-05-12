"""
Dynamic chart renderer using Plotly Express.
Reads chart_spec from pipeline state and renders bar, line, or pie charts.
All layout colours are explicitly set so charts are readable on any Streamlit theme.
"""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Optional

# Shared layout applied to every chart — white canvas, dark text, always readable.
_BASE_LAYOUT = dict(
    paper_bgcolor="#ffffff",
    plot_bgcolor="#f9f9f9",
    font=dict(family="Inter, sans-serif", color="#111111", size=13),
    title_font=dict(family="Inter, sans-serif", color="#111111", size=17),
    margin=dict(l=60, r=30, t=60, b=60),
    colorway=px.colors.qualitative.Bold,
    xaxis=dict(
        title_font=dict(color="#111111", size=13),
        tickfont=dict(color="#111111", size=12),
        linecolor="#cccccc",
        gridcolor="#e8e8e8",
    ),
    yaxis=dict(
        title_font=dict(color="#111111", size=13),
        tickfont=dict(color="#111111", size=12),
        linecolor="#cccccc",
        gridcolor="#e8e8e8",
    ),
    legend=dict(
        font=dict(color="#111111", size=12),
        title_font=dict(color="#111111"),
        bgcolor="rgba(255,255,255,0.85)",
        bordercolor="#cccccc",
        borderwidth=1,
    ),
)


def render_chart(query_results: list, chart_spec: Optional[dict]) -> Optional[go.Figure]:
    """Render a Plotly chart from query results and a chart specification.

    Args:
        query_results: List of dicts from SQL execution.
        chart_spec:    Dict with keys 'type', 'x_col', 'y_col', 'title',
                       'x_axis_label', 'y_axis_label'.

    Returns:
        Plotly Figure or None if rendering is not possible.
    """
    if not query_results or not chart_spec:
        return None

    df = pd.DataFrame(query_results)
    chart_type = chart_spec.get("type", "bar")
    x_col = chart_spec.get("x_col")
    y_col = chart_spec.get("y_col")
    title = chart_spec.get("title", "Query Results")

    # Graceful column fallback
    if x_col not in df.columns or (y_col and y_col not in df.columns):
        x_col = df.columns[0] if len(df.columns) > 0 else None
        y_col = df.columns[1] if len(df.columns) > 1 else None

    if not x_col:
        return None

    x_label = chart_spec.get("x_axis_label", x_col.replace("_", " ").title() if x_col else "")
    y_label = chart_spec.get("y_axis_label", y_col.replace("_", " ").title() if y_col else "")
    labels = {x_col: x_label, y_col: y_label} if y_col else {x_col: x_label}

    try:
        if chart_type == "bar":
            fig = px.bar(
                df, x=x_col, y=y_col, title=title, labels=labels,
                color=x_col, color_discrete_sequence=px.colors.qualitative.Bold,
                text_auto=".3s",
            )
            fig.update_traces(textfont_color="#111111", textposition="outside")
            fig.update_layout(**_BASE_LAYOUT)

        elif chart_type == "line":
            fig = px.line(
                df, x=x_col, y=y_col, title=title, labels=labels,
                markers=True, line_shape="spline",
                color_discrete_sequence=["#2563eb"],
            )
            fig.update_traces(marker_size=8, line_width=3)
            fig.update_layout(**_BASE_LAYOUT)

        elif chart_type == "pie":
            fig = px.pie(
                df, names=x_col, values=y_col, title=title,
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Bold,
            )
            fig.update_traces(
                textfont=dict(color="#111111", size=13),
                textinfo="label+percent",
            )
            layout = {k: v for k, v in _BASE_LAYOUT.items() if k not in ("xaxis", "yaxis")}
            fig.update_layout(**layout)

        else:
            return None

        return fig

    except Exception as e:
        print(f"[charts] render error: {e}")
        return None
