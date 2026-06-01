from sqlalchemy import text
from sqlalchemy.engine import Engine

from backend.app.config import get_settings
from backend.app.tools.sql_validation_tool import ensure_limit


def execute_sql(engine: Engine, sql: str) -> list[dict]:
    settings = get_settings()
    limited_sql = ensure_limit(sql, settings.sql_default_limit)
    with engine.connect() as connection:
        connection.execute(text(f"SET statement_timeout = {settings.sql_query_timeout_seconds * 1000}"))
        result = connection.execute(text(limited_sql))
        return [dict(row._mapping) for row in result]
