"""
Security utilities for MediCore.

Two layers of protection:
  1. Prompt injection sanitisation — strips control characters and injection
     payloads from raw user input before it reaches any LLM.
  2. SQL safety validation — rule-based pre-execution guard that operates on
     the LLM-generated SQL before it touches the database.
"""
import re
from typing import Tuple

# ── 1. Prompt Injection Sanitisation ─────────────────────────────────────────

# Known prompt-injection trigger phrases (case-insensitive).
_INJECTION_PATTERNS = re.compile(
    r"(ignore\s+(all\s+)?(previous|prior|above)\s+instructions?"
    r"|forget\s+(everything|all|your\s+instructions?)"
    r"|you\s+are\s+now\s+(a\s+)?(?:an?\s+)?\w+"  # "you are now a ..."
    r"|disregard\s+(all\s+)?instructions?"
    r"|act\s+as\s+(if\s+you\s+are\s+)?\w+"
    r"|pretend\s+(you\s+are|to\s+be)"
    r"|system\s*:\s*"          # Fake system-role injection
    r"|<\s*/?system\s*>"       # XML-style role tags
    r"|###\s*instruction"      # Markdown instruction override
    r"|\[INST\]|\[/INST\]"    # Llama instruction tokens
    r")",
    re.IGNORECASE,
)

# Strip null bytes, zero-width chars, directional overrides, and other
# invisible Unicode that can be used to hide injections from human review.
_INVISIBLE_CHARS = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f"   # ASCII control chars (except \t \n \r)
    r"\u200b-\u200f"                        # Zero-width spaces / joiners
    r"\u202a-\u202e"                        # Bidirectional overrides
    r"\u2060-\u206f"                        # Word joiner etc.
    r"\ufeff]",                             # BOM
)

# Hard limit on user input length to prevent prompt-stuffing attacks.
_MAX_INPUT_LENGTH = 1_000


def sanitise_user_input(raw: str) -> Tuple[str, bool, str]:
    """Sanitise raw user input before passing it to any LLM.

    Steps:
      - Strip invisible/control characters.
      - Enforce a maximum input length.
      - Detect and reject prompt-injection trigger phrases.

    Args:
        raw: The raw string from the UI input widget.

    Returns:
        Tuple of (cleaned_text, is_safe, rejection_reason).
        If is_safe is False, the pipeline should route to fallback immediately.
    """
    # Remove invisible chars
    cleaned = _INVISIBLE_CHARS.sub("", raw).strip()

    # Length guard
    if len(cleaned) > _MAX_INPUT_LENGTH:
        return (
            cleaned[:_MAX_INPUT_LENGTH],
            False,
            f"Input exceeds maximum allowed length ({_MAX_INPUT_LENGTH} characters).",
        )

    # Prompt injection detection
    match = _INJECTION_PATTERNS.search(cleaned)
    if match:
        return (
            cleaned,
            False,
            f"Prompt injection attempt detected: '{match.group()[:60]}'. Request blocked.",
        )

    return cleaned, True, ""


# ── 2. SQL Safety Validation ──────────────────────────────────────────────────

# Destructive / privilege-escalating SQL statement types.
# Pattern uses word boundaries so 'EXECUTE' inside an identifier doesn't match.
_DANGEROUS_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|TRUNCATE|ALTER|INSERT|UPDATE|CREATE|GRANT|REVOKE"
    r"|EXEC|EXECUTE|CALL|COPY|VACUUM|ANALYZE|REINDEX|CLUSTER"
    r"|SET\s+ROLE|SET\s+SESSION|RESET\s+ALL"        # Privilege escalation
    r"|pg_read_file|pg_write_file|lo_export|lo_import"  # File system access
    r"|dblink|postgres_fdw"                          # Remote access extensions
    r")\b",
    re.IGNORECASE,
)

# Inline-comment and block-comment obfuscation patterns.
# e.g.  SEL/**/ECT  or  SELECT 1; DROP TABLE patients--
_COMMENT_OBFUSCATION = re.compile(r"/\*.*?\*/|--[^\n]*", re.DOTALL)

# Stacked statement detector — a second SQL keyword after a semicolon.
_STACKED_STATEMENTS = re.compile(r";\s*\w", re.IGNORECASE)

ALLOWED_TABLES = {
    "patients", "doctors", "specialties", "appointments", "admissions",
    "diagnoses", "lab_orders", "prescriptions", "billing_invoices",
    "payments", "departments", "staff",
}


def validate_sql(sql: str) -> Tuple[bool, str]:
    """Multi-layer SQL safety check before execution.

    Layers:
      1. Strip SQL comments to defeat obfuscation.
      2. Reject stacked statements (semicolon-separated queries).
      3. Enforce SELECT-only (must start with SELECT after stripping).
      4. Keyword blocklist scan on the de-obfuscated text.
      5. Table whitelist — only allow known schema tables.

    Args:
        sql: LLM-generated SQL string to validate.

    Returns:
        Tuple of (is_valid, reason_string).
    """
    # Layer 1 — Strip comments to expose hidden keywords
    stripped_comments = _COMMENT_OBFUSCATION.sub(" ", sql).strip().rstrip(";")

    # Layer 2 — Stacked statement guard
    if _STACKED_STATEMENTS.search(stripped_comments):
        return False, "Stacked SQL statements detected (semicolons not allowed). Blocked."

    # Layer 3 — Must start with SELECT
    first_token = stripped_comments.split()[0].upper() if stripped_comments.split() else ""
    if first_token != "SELECT":
        return (
            False,
            f"Only SELECT queries are permitted. Got '{first_token}'. Destructive SQL blocked.",
        )

    # Layer 4 — Dangerous keyword scan on comment-stripped text
    match = _DANGEROUS_KEYWORDS.search(stripped_comments)
    if match:
        return False, f"Dangerous keyword detected: '{match.group()[:40]}'. Blocked."

    # Layer 5 — Table whitelist
    referenced_pairs = re.findall(
        r"\b(?:FROM|JOIN)\s+([a-zA-Z_]\w*)", stripped_comments, re.IGNORECASE
    )
    unknown = set(referenced_pairs) - ALLOWED_TABLES
    if unknown:
        return False, f"Unknown table(s) referenced: {unknown}. Not in allowed schema."

    return True, "SQL passed safety validation."
