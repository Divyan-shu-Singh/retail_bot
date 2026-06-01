import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response

from backend.app.api.routes import conversations, health
from backend.app.config import get_settings
from backend.app.db.init_db import initialize_chat_store
from backend.app.observability.logging import configure_logging, new_request_id, request_id_ctx
from backend.app.observability.mlflow_tracing import configure_mlflow, trace_span


settings = get_settings()
configure_logging(settings.log_level)
configure_mlflow()
logger = logging.getLogger(__name__)

app = FastAPI(title="Retail Analytics Assistant", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(conversations.router)


@app.on_event("startup")
def startup() -> None:
    initialize_chat_store(settings)
    logger.info("Application started", extra={"event": "app_started"})


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next) -> Response:
    request_id = request.headers.get("X-Request-ID") or new_request_id()
    request.state.request_id = request_id
    token = request_id_ctx.set(request_id)
    start = time.perf_counter()
    try:
        with trace_span("api.request", request_id=request_id, path=request.url.path, method=request.method):
            response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "Request completed",
            extra={
                "event": "request_completed",
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response
    except Exception:
        logger.exception(
            "Request failed",
            extra={"event": "request_failed", "method": request.method, "path": request.url.path},
        )
        raise
    finally:
        request_id_ctx.reset(token)
