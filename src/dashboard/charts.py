"""
Dynamic chart renderer using Plotly.
Reads chart_spec from pipeline state and renders bar, line, or pie charts.
"""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Optional


def render_chart(query_results: list, chart_spec: Optional[dict]) -> Optional[go.Figure]:
    """Render a Plotly chart from query results and a chart specification.

    Args:
        query_results: List of dicts from SQL execution.
        chart_spec: Dict with keys 'type', 'x_col', 'y_col', 'title'.

    Returns:
        Plotly Figure or None if rendering not possible.
    """
    if not query_results or not chart_spec:
        return None

    df = pd.DataFrame(query_results)
    chart_type = chart_spec.get("type", "bar")
    x_col = chart_spec.get("x_col")
    y_col = chart_spec.get("y_col")
    title = chart_spec.get("title", "Query Results")

    # Graceful fallback if specified columns don't exist
    if x_col not in df.columns or (y_col and y_col not in df.columns):
        x_col = df.columns[0] if len(df.columns) > 0 else None
        y_col = df.columns[1] if len(df.columns) > 1 else None

    if not x_col:
        return None

    x_label = chart_spec.get("x_axis_label", x_col.replace("_", " ").title() if x_col else "")
    y_label = chart_spec.get("y_axis_label", y_col.replace("_", " ").title() if y_col else "")
    
    labels = {x_col: x_label}
    if y_col:
        labels[y_col] = y_label

    try:
        if chart_type == "bar":
            fig = px.bar(df, x=x_col, y=y_col, title=title,
                         labels=labels)
        elif chart_type == "line":
            fig = px.line(df, x=x_col, y=y_col, title=title,
                          markers=True,
                          labels=labels)
        elif chart_type == "pie":
            fig = px.pie(df, names=x_col, values=y_col, title=title)
        else:
            return None

        fig.update_layout(
            plot_bgcolor="white",
            paper_bgcolor="white",
            font_family="Inter, sans-serif",
        )
        return fig

    except Exception:
        return None
