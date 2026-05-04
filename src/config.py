"""Central configuration — loads all env vars with validation."""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Groq
    GROQ_API_KEY: str = os.environ["GROQ_API_KEY"]
    GROQ_ROUTER_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_VALIDATOR_MODEL: str = "mixtral-8x7b-32768"
    GROQ_FALLBACK_MODEL: str = "llama-3.1-8b-instant"

    # Google Gemini
    GOOGLE_API_KEY: str = os.environ["GOOGLE_API_KEY"]
    GEMINI_GENERATOR_MODEL: str = "gemini-1.5-pro"
    GEMINI_INTERPRETER_MODEL: str = "gemini-1.5-flash"

    # Database
    DB_URL: str = (
        f"postgresql+psycopg2://{os.environ['DB_USER']}:{os.environ['DB_PASSWORD']}"
        f"@{os.environ.get('DB_HOST','localhost')}:{os.environ.get('DB_PORT','5432')}"
        f"/{os.environ.get('DB_NAME','medicore')}"
    )

    # LangFuse
    LANGFUSE_PUBLIC_KEY: str = os.environ["LANGFUSE_PUBLIC_KEY"]
    LANGFUSE_SECRET_KEY: str = os.environ["LANGFUSE_SECRET_KEY"]
    LANGFUSE_HOST: str = os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com")

    # Agent settings
    MAX_RETRIES: int = 3
    MAX_QUERY_ROWS: int = 500
