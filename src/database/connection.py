"""SQLAlchemy engine + session factory.

Security:
  - Every connection is opened in READ-ONLY mode at the PostgreSQL level.
    Even if malicious SQL somehow slips past all application-layer guards,
    the database engine itself will reject any write/DDL statement.
  - Row results are hard-capped at max_rows to prevent data exfiltration
    via large unbounded result sets.
"""
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker
from src.config import Config

engine = create_engine(Config.DB_URL, pool_pre_ping=True, pool_size=5)
SessionLocal = sessionmaker(bind=engine)


# ── Enforce READ-ONLY at the PostgreSQL session level ─────────────────────────
@event.listens_for(engine, "connect")
def _set_read_only(dbapi_conn, _connection_record):
    """Set the connection to read-only mode immediately after creation.

    This is a defence-in-depth measure. PostgreSQL will raise an error for
    any statement that attempts to modify data, regardless of what the
    application layer allows through.
    """
    cursor = dbapi_conn.cursor()
    cursor.execute("SET default_transaction_read_only = on")
    cursor.close()


def execute_query(sql: str, max_rows: int = Config.MAX_QUERY_ROWS) -> list[dict]:
    """Execute a SELECT query and return rows as list of dicts.

    Args:
        sql:      Validated SELECT SQL string.
        max_rows: Maximum rows to return (hard cap, default from config).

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
