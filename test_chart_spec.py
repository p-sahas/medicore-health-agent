import asyncio
import json
from src.graph.pipeline import run_pipeline

result = run_pipeline(
    user_query="What are the top 5 revenue-generating departments?",
    conversation_history=[],
    model_overrides={"groq": "llama-3.1-70b-versatile", "gemini": "gemini-2.5-flash"}
)

print("---QUERY RESULTS---")
print(result.get("query_results"))
print("\n---CHART SPEC---")
print(result.get("chart_spec"))
print("\n---INSIGHT SUMMARY---")
print(result.get("insight_summary"))
