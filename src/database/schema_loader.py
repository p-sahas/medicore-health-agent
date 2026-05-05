"""
Dynamically introspects the PostgreSQL schema and builds a rich,
LLM-ready schema description string with table names, columns,
data types, foreign keys, and 3-row samples.
"""
from sqlalchemy import inspect, text
from src.database.connection import engine


def get_schema_context() -> str:
    """Build a dynamic schema context string for LLM prompts.

    Returns:
        Multi-line string describing all 12 tables with columns,
        types, FKs, and sample rows.
    """
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    schema_parts = []

    for table in tables:
        columns = inspector.get_columns(table)
        fks = inspector.get_foreign_keys(table)

        col_lines = []
        for col in columns:
            col_lines.append(f"  - {col['name']} ({col['type']})")

        fk_lines = []
        for fk in fks:
            for col, ref_col in zip(fk["constrained_columns"], fk["referred_columns"]):
                fk_lines.append(f"  - {table}.{col} → {fk['referred_table']}.{ref_col}")

        # Get 3 sample rows
        try:
            with engine.connect() as conn:
                rows = conn.execute(text(f"SELECT * FROM {table} LIMIT 3")).fetchall()
                sample_str = "\n".join(f"  {dict(zip([c['name'] for c in columns], row))}" for row in rows)
        except Exception:
            sample_str = "  (no sample available)"

        block = f"TABLE: {table}\nCOLUMNS:\n" + "\n".join(col_lines)
        if fk_lines:
            block += "\nFOREIGN KEYS:\n" + "\n".join(fk_lines)
        block += f"\nSAMPLE ROWS:\n{sample_str}"
        schema_parts.append(block)

    return "\n\n".join(schema_parts)


# Cache the schema at module load time (expensive introspection, do once)
SCHEMA_CONTEXT: str = get_schema_context()
