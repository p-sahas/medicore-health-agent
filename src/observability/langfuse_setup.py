"""LangFuse client initialisation and LangChain callback handler."""
from langfuse import Langfuse
from langfuse.callback import CallbackHandler
from src.config import Config

# Singleton LangFuse client
langfuse_client = Langfuse(
    public_key=Config.LANGFUSE_PUBLIC_KEY,
    secret_key=Config.LANGFUSE_SECRET_KEY,
    host=Config.LANGFUSE_HOST,
)


def get_langfuse_handler(trace_name: str, user_id: str = "medicore-user") -> CallbackHandler:
    """Create a per-request LangFuse callback handler.

    Args:
        trace_name: Human-readable name for the LangFuse trace.
        user_id: User identifier for trace grouping.

    Returns:
        Configured CallbackHandler to pass to LangChain invoke calls.
    """
    return CallbackHandler(
        public_key=Config.LANGFUSE_PUBLIC_KEY,
        secret_key=Config.LANGFUSE_SECRET_KEY,
        host=Config.LANGFUSE_HOST,
        trace_name=trace_name,
        user_id=user_id,
    )
