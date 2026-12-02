"""Langfuse observability over OpenTelemetry."""

import base64

from . import config


def setup_langfuse(session_id: str):
    """Send LiveKit agent traces to Langfuse when the LANGFUSE_* keys are set."""
    public_key = config.LANGFUSE_PUBLIC_KEY
    secret_key = config.LANGFUSE_SECRET_KEY
    base_url = config.LANGFUSE_BASE_URL
    if not (public_key and secret_key and base_url):
        return None

    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    from livekit.agents.telemetry import set_tracer_provider

    auth = base64.b64encode(f"{public_key}:{secret_key}".encode()).decode()
    exporter = OTLPSpanExporter(
        endpoint=f"{base_url.rstrip('/')}/api/public/otel/v1/traces",
        headers={"Authorization": f"Basic {auth}"},
    )
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(exporter))
    set_tracer_provider(
        provider,
        metadata={"langfuse.session.id": session_id, "langfuse.trace.name": config.AI_AGENT_NAME},
    )
    return provider
