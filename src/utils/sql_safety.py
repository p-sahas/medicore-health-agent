"""SQL validation helpers — safety, syntax, and schema checks."""
import re
from typing import Tuple


DANGEROUS_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|TRUNCATE|ALTER|INSERT|UPDATE|CREATE|GRANT|REVOKE|EXEC|EXECUTE)\b",
    re.IGNORECASE,
)

ALLOWED_TABLES = {
    "patients", "doctors", "specialties", "appointments", "admissions",
    "diagnoses", "lab_orders", "prescriptions", "billing_invoices",
    "payments", "departments", "staff",
}


def validate_sql(sql: str) -> Tuple[bool, str]:
    """Check SQL for dangerous operations and unknown tables.

    Args:
        sql: SQL string to validate.

    Returns:
        Tuple of (is_valid, reason_string).
    """
    stripped = sql.strip().rstrip(";")

    # Must start with SELECT
    if not stripped.upper().startswith("SELECT"):
        return False, "Only SELECT queries are permitted. Destructive SQL blocked."

    # Check for dangerous keywords in the full statement
    match = DANGEROUS_KEYWORDS.search(stripped)
    if match:
        return False, f"Dangerous keyword detected: '{match.group()}'. Blocked."

    # Check table names (simple heuristic — extract words after FROM/JOIN)
    referenced = set(re.findall(r"\bFROM\s+(\w+)|\bJOIN\s+(\w+)", stripped, re.IGNORECASE))
    all_referenced = {t for pair in referenced for t in pair if t}
    unknown = all_referenced - ALLOWED_TABLES
    if unknown:
        return False, f"Unknown table(s) referenced: {unknown}. Check schema."

    return True, "SQL passed safety validation."
