import asyncio
from src.agents.result_interpreter import interpret_results

state = {
    "user_query": "What are the top 5 revenue-generating departments?",
    "query_results": [
        {"department": "Cardiology", "revenue": 500000},
        {"department": "Orthopedics", "revenue": 450000},
        {"department": "Neurology", "revenue": 400000},
        {"department": "Oncology", "revenue": 350000},
        {"department": "Pediatrics", "revenue": 300000}
    ]
}

result = interpret_results(state)
print("CHART SPEC:", result.get("chart_spec"))
print("INSIGHT SUMMARY:", result.get("insight_summary"))
