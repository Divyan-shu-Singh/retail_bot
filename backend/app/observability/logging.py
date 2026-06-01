import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from uuid import uuid4


request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)
conversation_id_ctx: ContextVar[str | None] = ContextVar("conversation_id", default=None)
agent_run_id_ctx: ContextVar[str | None] = ContextVar("agent_run_id", default=None)


def new_request_id() -> str:
    return f"req_{uuid4().hex}"


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.name,
            "event": getattr(record, "event", record.funcName),
            "request_id": getattr(record, "request_id", None) or request_id_ctx.get(),
            "conversation_id": getattr(record, "conversation_id", None) or conversation_id_ctx.get(),
            "agent_run_id": getattr(record, "agent_run_id", None) or agent_run_id_ctx.get(),
        }
        for key, value in record.__dict__.items():
            if key.startswith("_") or key in payload or key in logging.LogRecord("", 0, "", 0, "", (), None).__dict__:
                continue
            try:
                json.dumps(value)
                payload[key] = value
            except TypeError:
                payload[key] = str(value)
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
