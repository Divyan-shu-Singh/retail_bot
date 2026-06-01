from sqlalchemy import inspect
from sqlalchemy.engine import Engine


DEFAULT_RETAIL_TABLES = {"sales_data"}


# def get_schema_context(engine: Engine, allowed_tables: set[str] | None = None) -> str:
#     allowed = allowed_tables or DEFAULT_RETAIL_TABLES
#     inspector = inspect(engine)
#     tables = [table for table in inspector.get_table_names() if table in allowed]
#     if not tables:
#         tables = inspector.get_table_names()[:10]

#     lines: list[str] = []
#     for table in tables:
#         columns = inspector.get_columns(table)
#         column_text = ", ".join(f"{column['name']} {column['type']}" for column in columns)
#         lines.append(f"{table}({column_text})")
#     return "\n".join(lines)

def get_schema_context(engine: Engine, allowed_tables: set[str] | None = None) -> str:
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    if allowed_tables:
        tables = [table for table in tables if table in allowed_tables]

    lines = []
    for table in tables:
        columns = inspector.get_columns(table)
        column_text = ", ".join(f"{column['name']} {column['type']}" for column in columns)
        lines.append(f"{table}({column_text})")

    return "\n".join(lines)