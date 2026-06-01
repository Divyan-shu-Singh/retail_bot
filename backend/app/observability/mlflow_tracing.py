from contextlib import contextmanager
from typing import Iterator

from backend.app.config import get_settings


def configure_mlflow() -> None:
    settings = get_settings()
    if not settings.mlflow_tracking_uri:
        return
    try:
        import mlflow

        mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
        mlflow.set_experiment("retail_analytics_assistant")
    except Exception:
        # Tracing should not prevent the local app from starting.
        return


@contextmanager
def trace_span(name: str, **attributes: object) -> Iterator[None]:
    if not get_settings().mlflow_tracking_uri:
        yield
        return
    try:
        import mlflow

        with mlflow.start_span(name=name) as span:
            for key, value in attributes.items():
                span.set_attribute(key, value)
            yield
    except Exception:
        yield
