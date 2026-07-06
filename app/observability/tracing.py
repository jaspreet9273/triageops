from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.trace import Span, Status, StatusCode

_configured = False


def configure_tracing(service_name: str = "triageops") -> None:
    global _configured
    if _configured:
        return

    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)
    _configured = True


def get_tracer(name: str) -> trace.Tracer:
    return trace.get_tracer(name)


@contextmanager
def traced_agent_step(
    tracer: trace.Tracer,
    step_name: str,
    ticket_id: str,
    **attributes: Any,
) -> Iterator[Span]:
    with tracer.start_as_current_span(step_name) as span:
        span.set_attribute("ticket_id", ticket_id)
        for key, value in attributes.items():
            span.set_attribute(key, value)
        yield span
        span.set_status(Status(StatusCode.OK))
