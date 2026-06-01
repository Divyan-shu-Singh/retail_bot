# Retail Analytics Assistant

V1 implementation of an agentic retail analytics chatbot using FastAPI, LangGraph,
PostgreSQL, SQLAlchemy, MLflow tracing hooks, and Streamlit.

## Setup

1. Create and activate a Python 3.12+ environment.
2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and update database/model settings.
4. Ensure PostgreSQL has:
   - A chat database from `DB_NAME_CHAT`
   - A retail analytics database from `DB_NAME_SQL`

## Run Backend

```powershell
uvicorn backend.app.main:app --reload
```

Health check:

```text
http://localhost:8000/health
```

## Run Frontend

```powershell
streamlit run frontend/streamlit_app.py
```

## Notes

- Chat persistence tables are created automatically on backend startup.
- SQL is validated as read-only before execution.
- Without `GROQ_API_KEY`, the app uses simple local fallback SQL templates and result summaries for smoke testing.
- MLflow tracing is enabled when `MLFLOW_TRACKING_URI` is configured.
