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

    Returns:
        Configured CallbackHandler to pass to LangChain invoke calls.
    """
    return CallbackHandler(
        public_key=Config.LANGFUSE_PUBLIC_KEY,
        secret_key=Config.LANGFUSE_SECRET_KEY,
        host=Config.LANGFUSE_HOST,
    )
