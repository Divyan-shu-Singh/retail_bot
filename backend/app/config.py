import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _load_dotenv() -> dict[str, str]:
    env_path = Path(".env")
    values: dict[str, str] = {}
    if not env_path.exists():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def _get_env(values: dict[str, str], key: str, default: str) -> str:
    return os.getenv(key) or values.get(key) or default


@dataclass(frozen=True)
class Settings:
    app_env: str
    log_level: str
    db_user: str
    db_password: str
    db_name_sql: str
    db_name_chat: str
    db_host: str
    db_port: int
    model_provider: str
    model_name: str
    groq_api_key: str | None
    sql_query_timeout_seconds: int
    sql_default_limit: int
    memory_message_limit: int
    mlflow_tracking_uri: str | None

    @property
    def retail_database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name_sql}"
        )

    @property
    def chat_database_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name_chat}"
        )


@lru_cache
def get_settings() -> Settings:
    env = _load_dotenv()
    return Settings(
        app_env=_get_env(env, "APP_ENV", "local"),
        log_level=_get_env(env, "LOG_LEVEL", "INFO"),
        db_user=_get_env(env, "DB_USER", "postgres"),
        db_password=_get_env(env, "DB_PASSWORD", "admin"),
        db_name_sql=_get_env(env, "DB_NAME_SQL", "analytics"),
        db_name_chat=_get_env(env, "DB_NAME_CHAT", "retail_chat"),
        db_host=_get_env(env, "DB_HOST", "localhost"),
        db_port=int(_get_env(env, "DB_PORT", "5432")),
        model_provider=_get_env(env, "MODEL_PROVIDER", "groq"),
        model_name=_get_env(env, "MODEL_NAME", "llama-3.3-70b-versatile"),
        groq_api_key=_get_env(env, "GROQ_API_KEY", "") or None,
        sql_query_timeout_seconds=int(_get_env(env, "SQL_QUERY_TIMEOUT_SECONDS", "20")),
        sql_default_limit=int(_get_env(env, "SQL_DEFAULT_LIMIT", "100")),
        memory_message_limit=int(_get_env(env, "MEMORY_MESSAGE_LIMIT", "20")),
        mlflow_tracking_uri=_get_env(env, "MLFLOW_TRACKING_URI", "") or None,
    )
