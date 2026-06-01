import logging

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

from backend.app.config import Settings
from backend.app.db.models import Base
from backend.app.db.session import chat_engine


logger = logging.getLogger(__name__)


def ensure_chat_database(settings: Settings) -> None:
    connection = psycopg2.connect(
        dbname="postgres",
        user=settings.db_user,
        password=settings.db_password,
        host=settings.db_host,
        port=settings.db_port,
    )
    connection.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (settings.db_name_chat,))
            exists = cursor.fetchone() is not None
            if not exists:
                cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(settings.db_name_chat)))
                logger.info(
                    "Created chat database",
                    extra={"event": "chat_database_created", "database": settings.db_name_chat},
                )
    finally:
        connection.close()


def initialize_chat_store(settings: Settings) -> None:
    ensure_chat_database(settings)
    Base.metadata.create_all(bind=chat_engine)
