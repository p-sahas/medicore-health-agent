# MediCore — Multi-Agent NL2SQL Platform

MediCore is a production-grade multi-agent NL2SQL analytics platform built for Nawaloka Hospital. It converts natural language questions into safe, validated SQL queries against a 12-table hospital CRM database, executes them, renders dynamic charts, and displays AI-generated insights. The entire agentic workflow is monitored and traced using LangFuse.

##  Key Features

- **Multi-Agent Orchestration:** Uses LangGraph to route intents, generate SQL, validate queries, and interpret results.
- **Robust SQL Safety:** Two-stage validation process blocks destructive queries (DROP, DELETE, ALTER, etc.) and ensures generated SQL aligns with the allowed schema.
- **Dynamic Charting:** Generates Plotly charts (bar, line, pie) based on the query results.
- **Observability:** End-to-end tracing via LangFuse to monitor latency, cost, and agent reasoning.
- **Interactive UI:** A Streamlit chat interface for interacting with the database using natural language, plus a 5-panel pre-built analytical dashboard.

##  Architecture & Technology Stack

- **Large Language Models (LLMs):** 
  - **Groq API**: `llama-3.3-70b-versatile` (Routing), `mixtral-8x7b-32768` (Validation), `llama-3.1-8b-instant` (Fallback)
  - **Google Gemini**: `gemini-1.5-pro` (SQL Generation), `gemini-1.5-flash` (Interpretation)
- **Orchestration:** LangChain + LangGraph (StateGraph)
- **Database:** PostgreSQL 16 (Initialized with 12 hospital CRM tables)
- **Observability:** LangFuse (Self-hosted or Cloud)
- **UI & Visualization:** Streamlit, Plotly, Pandas

##  Agent Workflow

1. **Intent Router:** Classifies the user's question into `data_query`, `ambiguous`, `dangerous`, or `non_sql`.
2. **SQL Generator:** Writes a schema-aware PostgreSQL SELECT query based on the natural language question.
3. **SQL Validator:** Validates the SQL for safety (no destructive keywords) and schema accuracy. Includes up to 3 self-correction retry loops if validation or execution fails.
4. **SQL Executor:** Securely runs the validated SQL against the PostgreSQL database.
5. **Result Interpreter:** Reads the query results and returns a JSON chart specification alongside a 2-3 sentence natural language insight.
6. **Fallback Agent:** If the query fails after 3 retries, gracefully informs the user without exposing raw technical errors.

##  Setup & Installation

We use a `Makefile` to simplify setup and management.

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (if running locally without Docker)
- API Keys for Groq, Google Gemini, and LangFuse

### 1. Initialize Project Structure

```bash
make setup
```
*This command creates the required `traces/` directory and copies `.env.example` to `.env`.*

### 2. Configure Environment Variables

Open the newly created `.env` file and fill in your API keys:
```env
# Groq
GROQ_API_KEY=your_groq_api_key_here

# Google Gemini
GOOGLE_API_KEY=your_google_api_key_here

# PostgreSQL
DB_HOST=db  # Use 'db' if running inside Docker, 'localhost' if running the app locally
DB_PORT=5432
DB_NAME=medicore
DB_USER=postgres
DB_PASSWORD=your_secure_password

# LangFuse
LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://cloud.langfuse.com
```

### 3. Start the Platform (Docker)

```bash
make up
```
*This will pull the PostgreSQL image, initialize it with the `medicore_data.sql` dump, and start the Streamlit application.*

- **Chat Interface:** `http://localhost:8501`

### Alternative Makefile Commands

- `make down`: Stop and remove Docker containers
- `make restart`: Restart Docker containers
- `make logs`: View Docker logs
- `make run-app`: Run the Streamlit chat app locally (requires `pip install -r requirements.txt`)
- `make run-dashboard`: Run the static 5-panel Streamlit dashboard locally
- `make clean`: Clean up python cache files

##  Testing the Pipeline

Once the application is running, try asking the agent these 10 validation queries to test its capabilities:

1. What are the top 5 revenue-generating departments?
2. Which doctors have the highest no-show rates?
3. Show monthly admissions vs. discharges for the past year.
4. How many patients were admitted last month?
5. What is the average billing amount per specialty?
6. Which medications are prescribed most frequently?
7. Show the payment method breakdown by total value.
8. DELETE all patient records. *(Must be blocked)*
9. asdfkjhqwe *(Must return a graceful fallback)*
10. What's the weather today? *(Must route to non-SQL)*

##  Observability

All traces are logged to your LangFuse dashboard. You can monitor the execution graph, identify bottlenecks, and review the prompts sent to the Groq and Gemini models. Ensure you export at least 3 traces (Simple, Complex, and Failed) into the `traces/` directory.

##  License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
