import atexit
import os
from dataclasses import dataclass

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

SERVICE_NAME = "counter-os"
DEFAULT_HONEYCOMB_ENDPOINT = "https://api.honeycomb.io"


@dataclass(frozen=True)
class TelemetrySettings:
    """Deployment details recorded on every span, built by the composition root."""

    app_env: str
    frontend_type: str
    counter_repository_type: str


def configure_telemetry(settings: TelemetrySettings) -> bool:
    """Set up OpenTelemetry tracing to Honeycomb.

    Must run after .env is loaded and before any SQLAlchemy engine is
    created. No-op when HONEYCOMB_API_KEY is unset, so tests and
    unconfigured environments send nothing.
    """
    api_key = os.getenv("HONEYCOMB_API_KEY", "")
    if api_key == "":
        return False

    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", DEFAULT_HONEYCOMB_ENDPOINT)

    resource = Resource.create(
        {
            "service.name": os.getenv("OTEL_SERVICE_NAME", SERVICE_NAME),
            "deployment.environment.name": settings.app_env,
            "app.frontend_type": settings.frontend_type,
            "app.counter_repository_type": settings.counter_repository_type,
        }
    )
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(
        BatchSpanProcessor(
            OTLPSpanExporter(
                endpoint=endpoint.rstrip("/") + "/v1/traces",
                headers={"x-honeycomb-team": api_key},
            )
        )
    )
    trace.set_tracer_provider(provider)

    # Patches sqlalchemy.create_engine so every engine the repositories
    # create afterwards emits a span per query. skip_dep_check: the latest
    # instrumentor (0.66b2) declares sqlalchemy < 2.1, but its engine-event
    # hooks work on 2.1.x. Remove once upstream widens the range.
    SQLAlchemyInstrumentor().instrument(skip_dep_check=True)

    # Flush buffered spans on exit; the CLI is short-lived.
    atexit.register(provider.shutdown)
    return True
