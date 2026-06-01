import re


BLOCKED_KEYWORDS = {
    "insert",
    "update",
    "delete",
    "drop",
    "alter",
    "truncate",
    "create",
    "copy",
    "grant",
    "revoke",
    "vacuum",
    "analyze",
}

_LIMIT_PATTERN = re.compile(r"\blimit\b", re.IGNORECASE)

def validate_sql(sql: str) -> tuple[bool, str | None, str | None]:
    cleaned = sql.strip().rstrip(";").strip()
    lowered = re.sub(r"\s+", " ", cleaned.lower())
    if not cleaned:
        return False, None, "SQL is empty."
    if ";" in cleaned:
        return False, None, "Only a single SQL statement is allowed."
    if not lowered.startswith("select") and not lowered.startswith("with"):
        return False, None, "Only read-only SELECT queries are allowed."
    tokens = set(re.findall(r"[a-z_]+", lowered))
    blocked = sorted(tokens.intersection(BLOCKED_KEYWORDS))
    if blocked:
        return False, None, f"Blocked SQL keyword(s): {', '.join(blocked)}."
    return True, cleaned, None


# def ensure_limit(sql: str, default_limit: int) -> str:
#     lowered = sql.lower()
#     if " limit " in lowered or lowered.endswith(" limit"):
#         return sql
#     return f"{sql}\nLIMIT {default_limit}"


def ensure_limit(sql: str, default_limit: int) -> str:
    if _LIMIT_PATTERN.search(sql):
        return sql

    return f"{sql.rstrip()}\nLIMIT {default_limit}"
