"""LangFuse client initialisation and LangChain callback handler."""
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler
from src.config import Config

# Singleton LangFuse client
langfuse_client = Langfuse(
    public_key=Config.LANGFUSE_PUBLIC_KEY,
    secret_key=Config.LANGFUSE_SECRET_KEY,
    host=Config.LANGFUSE_HOST,
)


def get_langfuse_handler() -> CallbackHandler:
    """Create a per-request LangFuse callback handler.

    In Langfuse v4, CallbackHandler only accepts `public_key` and
    `trace_context`. It internally calls get_client() which picks up
    LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY / LANGFUSE_HOST from the
    environment automatically.

    Returns:
        Configured CallbackHandler to pass to LangChain invoke calls.
    """
    return CallbackHandler()
