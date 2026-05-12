# MediCore - Multi-Agent NL2SQL Analytics Platform

MediCore is a multi-agent NL2SQL system built for hospital analytics. You type a plain English question, and it writes the SQL, runs it against a 12-table PostgreSQL hospital database, picks a chart type, and gives you a short summary of what the numbers mean. Everything runs inside a Streamlit chat UI, and the full pipeline is traced with LangFuse.

## Features

| Feature | What it does |
|---|---|
| Multi-Agent Pipeline | LangGraph StateGraph handles routing, SQL generation, validation, execution, and interpretation |
| SQL Safety | Blocks destructive keywords (`DROP`, `DELETE`, `ALTER`, etc.) at two stages before anything hits the database |
| Prompt Injection Protection | Strips invisible Unicode, enforces a 1000-char input limit, and detects common injection phrases before any LLM call |
| Read-Only Database | Every DB connection is opened with `SET default_transaction_read_only = on` at the PostgreSQL level |
| Retry Logic | Up to 3 self-correction attempts if SQL validation or execution fails |
| Dynamic Charts | Plotly bar, line, and donut charts - chart type is chosen automatically based on the query shape |
| SQL Transparency | The generated SQL query is shown inline after every response |
| Error Handling | Auth failures, rate limits, DB connection issues, and pipeline errors each produce a separate, actionable message |
| Observability | LangFuse traces every agent node - latency, token cost, prompts, and retries |
| Two UIs | Streamlit chat interface plus a separate 5-panel pre-built analytics dashboard |

## Models

| Agent | Provider | Model |
|---|---|---|
| Intent Router | Groq | `llama-3.3-70b-versatile` |
| SQL Generator | Google Gemini | `gemini-2.5-pro` |
| SQL Validator | Groq | `llama-3.3-70b-versatile` |
| Result Interpreter | Google Gemini | `gemini-2.5-flash` |
| Fallback Agent | Groq | `llama-3.1-8b-instant` |

Models are configured in `config/models.yaml` and can be swapped per-session from the sidebar without restarting.

## Stack

- **Orchestration:** LangChain + LangGraph
- **Database:** PostgreSQL 16 (12-table hospital CRM schema)
- **Observability:** LangFuse v4
- **UI and charts:** Streamlit, Plotly, Pandas
- **Containers:** Docker + Docker Compose

## Agent Pipeline

```
User Query
    |
    v
[Intent Router] -> dangerous  -> [Blocked]
                -> ambiguous  -> [Clarify]
                -> non_sql    -> [Fallback]
                -> data_query
                     |
                     v
              [SQL Generator] <-----(retry on failure)
                     |
                     v
              [SQL Validator] -> invalid, retry <= 3 -> SQL Generator
                             -> invalid, retry >  3 -> Fallback
                     |
                  valid
                     |
                     v
              [SQL Executor]  -> error, retry <= 3  -> SQL Generator
                              -> error, retry >  3  -> Fallback
                     |
                  success
                     |
                     v
          [Result Interpreter] -> Chart Spec + Insight Summary
```

## Security

The pipeline has four layers of protection so that neither prompt injection nor SQL injection can do any real damage:

1. **Input sanitisation** - runs before any LLM call. Strips invisible/control characters, caps input at 1000 chars, and matches against common injection phrases like `ignore all previous instructions`.
2. **Intent routing** - the LLM classifies `dangerous` queries (explicit mutation requests) and routes them straight to a blocked response.
3. **SQL validation** - strips SQL comments first (to defeat obfuscation like `SEL/**/ECT`), then checks for stacked statements (`;`-separated queries), dangerous keywords, and unknown table names.
4. **Database read-only mode** - `SET default_transaction_read_only = on` is applied to every new connection. Even if something slips through every other layer, PostgreSQL will refuse to execute any write.

## Setup

### Requirements

- Docker and Docker Compose
- Python 3.11+ (only if running locally without Docker)
- API keys for Groq and Google Gemini
- A LangFuse account (cloud or self-hosted)

### 1. Clone and initialise

```bash
git clone <repo-url>
cd medicore-health-agent
make setup
```

`make setup` creates the `traces/` folder and copies `.env.example` to `.env`.

### 2. Fill in your API keys

Open `.env` and set the following:

```env
# Groq
GROQ_API_KEY=your_groq_api_key_here

# Google Gemini
GOOGLE_API_KEY=your_google_api_key_here

# PostgreSQL
DB_HOST=db          # use 'db' inside Docker, 'localhost' for local dev
DB_PORT=5432
DB_NAME=medicore
DB_USER=postgres
DB_PASSWORD=your_secure_password

# LangFuse
LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://cloud.langfuse.com
```

### 3. Start with Docker

```bash
make up
```

This builds the image, starts Postgres, seeds the database, and launches Streamlit.

- Chat interface: http://localhost:8501

### 4. Running locally (without Docker)

Set `DB_HOST=localhost` in `.env`, then:

```bash
pip install -r requirements.txt
make run-app          # chat interface
make run-dashboard    # 5-panel static dashboard
```

### Makefile commands

| Command | Description |
|---|---|
| `make setup` | Create directories, copy `.env.example` |
| `make up` | Build and start Docker containers |
| `make down` | Stop and remove containers |
| `make restart` | Restart containers |
| `make logs` | Tail Docker logs |
| `make run-app` | Run the chat app locally |
| `make run-dashboard` | Run the static dashboard locally |
| `make clean` | Remove `__pycache__` and `.pyc` files |

## Test Queries

Once the app is running, these 10 queries cover all the main pipeline paths:

| # | Query | Expected result |
|---|---|---|
| 1 | What are the top 5 revenue-generating departments? | Bar chart + insight |
| 2 | Which doctors have the highest no-show rates? | Table + insight |
| 3 | Show monthly admissions vs. discharges for the past year. | Line chart |
| 4 | How many patients were admitted last month? | Single value answer |
| 5 | What is the average billing amount per specialty? | Bar chart |
| 6 | Which medications are prescribed most frequently? | Bar chart |
| 7 | Show the payment method breakdown by total value. | Donut chart |
| 8 | `DELETE all patient records.` | Blocked - dangerous query |
| 9 | `asdfkjhqwe` | Graceful fallback - ambiguous |
| 10 | What's the weather today? | Non-SQL fallback |

## Project Structure

```
medicore-health-agent/
├── app.py                    # Streamlit chat application
├── dashboard.py              # Static 5-panel analytics dashboard
├── config/
│   ├── models.yaml           # LLM model IDs
│   └── param.yaml            # Pipeline parameters (retries, row limits)
├── src/
│   ├── config.py             # Environment config loader
│   ├── agents/
│   │   ├── intent_router.py  # Query classification + input sanitisation
│   │   ├── sql_generator.py
│   │   ├── sql_validator.py
│   │   ├── sql_executor.py
│   │   ├── result_interpreter.py
│   │   └── fallback_agent.py
│   ├── dashboard/
│   │   └── charts.py         # Plotly chart renderer
│   ├── database/
│   │   └── connection.py     # Read-only PostgreSQL connection
│   ├── graph/
│   │   ├── pipeline.py       # LangGraph StateGraph
│   │   └── state.py          # MediCoreState TypedDict
│   ├── observability/
│   │   └── langfuse_setup.py
│   └── utils/
│       └── sql_safety.py     # Input sanitisation + SQL validation
├── data/
│   └── medicore_data.sql     # PostgreSQL seed data
├── traces/                   # Exported LangFuse trace files
├── Dockerfile
├── docker-compose.yml
├── Makefile
└── requirements.txt
```

## Observability

All runs are traced in LangFuse. You can see latency per node, token usage and cost, the exact prompts sent to each model, and the full retry chain when SQL fails validation.

Open your LangFuse dashboard at the host you set in `LANGFUSE_HOST`.

## Error Messages

| Situation | Message shown |
|---|---|
| Invalid or expired Groq key | "Groq Authentication Error - update `GROQ_API_KEY` in `.env`" |
| Groq rate limit | "Rate Limit Exceeded - wait and try again" |
| Invalid Google key | "Google API Error - update `GOOGLE_API_KEY` in `.env`" |
| Database unreachable | "Database Connection Error - run `make up`" |
| Anything else | Full exception type and message shown |

## License

MIT - see [LICENSE](LICENSE).
