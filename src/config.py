"""Central configuration — loads all env vars with validation."""
import os
from pathlib import Path
import yaml
from dotenv import load_dotenv

load_dotenv()

# Load models.yaml from the repo root (works locally and inside Docker at /app)
_MODELS_PATH = Path(__file__).resolve().parent.parent / "config" / "models.yaml"
with open(_MODELS_PATH) as _f:
    _MODELS = yaml.safe_load(_f)


class Config:
    # Groq
    GROQ_API_KEY: str = os.environ["GROQ_API_KEY"]
    GROQ_ROUTER_MODEL: str = _MODELS["groq"]["chat"]["strong"]    # llama-3.1-70b-versatile
    GROQ_VALIDATOR_MODEL: str = _MODELS["groq"]["chat"]["strong"]  # llama-3.1-70b-versatile
    GROQ_FALLBACK_MODEL: str = _MODELS["groq"]["chat"]["general"]  # llama-3.1-8b-instant

    # Google Gemini
    GOOGLE_API_KEY: str = os.environ["GOOGLE_API_KEY"]
    GEMINI_GENERATOR_MODEL: str = _MODELS["google"]["chat"]["strong"]   # gemini-2.5-pro
    GEMINI_INTERPRETER_MODEL: str = _MODELS["google"]["chat"]["general"] # gemini-2.5-flash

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
