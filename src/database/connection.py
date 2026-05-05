"""SQLAlchemy engine + session factory."""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from src.config import Config

engine = create_engine(Config.DB_URL, pool_pre_ping=True, pool_size=5)
SessionLocal = sessionmaker(bind=engine)

def execute_query(sql: str, max_rows: int = Config.MAX_QUERY_ROWS) -> list[dict]:
    """Execute a SELECT query and return rows as list of dicts.

    Args:
        sql: Validated SELECT SQL string.
        max_rows: Maximum rows to return (default 500).

    Returns:
        List of row dicts.

    Raises:
        RuntimeError: On query execution failure.
    """
    with engine.connect() as conn:
        result = conn.execute(text(sql))
        rows = result.fetchmany(max_rows)
        cols = result.keys()
        return [dict(zip(cols, row)) for row in rows]
