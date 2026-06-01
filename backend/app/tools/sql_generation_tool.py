from langchain_core.messages import HumanMessage, SystemMessage

from backend.app.config import get_settings


SYSTEM_PROMPT = """You generate safe PostgreSQL SELECT queries for retail analytics.
Use only the schema provided by the user. Return SQL only, without markdown.
Prefer aggregates for analytical questions. Do not use mutating statements."""


def _fallback_sql(question: str, schema_context: str) -> str:
    lowered = question.lower()
    if "sales_data(" in schema_context:
        if "top" in lowered and ("product" in lowered or "selling" in lowered):
            return (
                'SELECT "Description" AS product, SUM("Quantity") AS units_sold '
                'FROM sales_data WHERE "Description" IS NOT NULL '
                'GROUP BY "Description" ORDER BY units_sold DESC'
            )
        if "region" in lowered or "country" in lowered or "countries" in lowered:
            return (
                'SELECT "Country" AS region, SUM("Quantity" * "Price") AS revenue '
                'FROM sales_data GROUP BY "Country" ORDER BY revenue DESC'
            )
        if "trend" in lowered or "monthly" in lowered:
            return (
                'SELECT DATE_TRUNC(\'month\', "InvoiceDate") AS month, '
                'SUM("Quantity" * "Price") AS revenue '
                'FROM sales_data GROUP BY month ORDER BY month'
            )
        if "customer" in lowered or "segment" in lowered:
            return (
                'SELECT "Customer ID" AS customer_id, SUM("Quantity" * "Price") AS revenue '
                'FROM sales_data WHERE "Customer ID" IS NOT NULL '
                'GROUP BY "Customer ID" ORDER BY revenue DESC'
            )
        return "SELECT * FROM sales_data"

    if "top" in lowered and ("product" in lowered or "selling" in lowered):
        return (
            "SELECT p.description AS product, SUM(s.quantity) AS units_sold "
            "FROM sales s JOIN products p ON s.stock_code = p.stock_code "
            "GROUP BY p.description ORDER BY units_sold DESC"
        )
    if "region" in lowered or "country" in lowered or "countries" in lowered:
        return (
            "SELECT COALESCE(r.region_name, s.country) AS region, "
            "SUM(s.quantity * s.unit_price) AS revenue "
            "FROM sales s LEFT JOIN regions r ON s.country = r.country "
            "GROUP BY COALESCE(r.region_name, s.country) ORDER BY revenue DESC"
        )
    if "trend" in lowered or "monthly" in lowered:
        return (
            "SELECT DATE_TRUNC('month', s.invoice_date) AS month, "
            "SUM(s.quantity * s.unit_price) AS revenue "
            "FROM sales s GROUP BY month ORDER BY month"
        )
    first_table = schema_context.split("(")[0].strip() if schema_context else "sales"
    return f"SELECT * FROM {first_table}"


def generate_sql(question: str, messages: list[dict], schema_context: str) -> str:
    settings = get_settings()
    if settings.model_provider.lower() != "groq" or not settings.groq_api_key:
        return _fallback_sql(question, schema_context)

    try:
        from langchain_groq import ChatGroq

        llm = ChatGroq(model=settings.model_name, api_key=settings.groq_api_key, temperature=0)
        history = "\n".join(f"{message['role']}: {message['content']}" for message in messages[-8:])
        prompt = (
            f"Schema:\n{schema_context}\n\n"
            f"Recent conversation:\n{history}\n\n"
            f"Question:\n{question}\n\nSQL:"
        )
        response = llm.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
        return str(response.content).strip().strip("`").replace("sql\n", "", 1).strip()
    except Exception:
        return _fallback_sql(question, schema_context)
