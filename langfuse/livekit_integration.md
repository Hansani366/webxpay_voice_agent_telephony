# Langfuse + LiveKit Agents: key points

Source: <https://langfuse.com/integrations/frameworks/livekit> (Python path).
Full example from LiveKit: <https://github.com/livekit/agents/blob/main/examples/voice_agents/langfuse_trace.py>

LiveKit Agents emits OpenTelemetry spans (LLM calls, tool calls, turns, TTS/STT). Langfuse accepts OpenTelemetry spans, so you only need to send LiveKit's spans to Langfuse.

## Steps in the guide

1. **Install packages.** The guide installs `langfuse`, `livekit-agents`, the plugins it uses, `opentelemetry-sdk` and `python-dotenv`. Load `.env` yourself, because the example code does not.
2. **Set three environment variables:**
   - `LANGFUSE_SECRET_KEY` (`sk-lf-...`)
   - `LANGFUSE_PUBLIC_KEY` (`pk-lf-...`)
   - `LANGFUSE_BASE_URL`: the Langfuse server, either a Cloud region URL or a self-hosted one. `LANGFUSE_HOST` is the older name and is accepted as a fallback.
3. **Write `setup_langfuse(metadata=None)`:**
   - Read the three settings from arguments or from the environment. Raise an error if any is missing.
   - Create a `TracerProvider()` and pass it to `livekit.agents.telemetry.set_tracer_provider(provider, metadata=metadata)`.
   - Create `Langfuse(public_key=..., secret_key=..., base_url=..., tracer_provider=provider, should_export_span=lambda span: True)`. With `should_export_span` returning `True` every span is sent. By default the SDK sends only some spans, and LiveKit produces many internal ones.
   - Return the provider.
4. **In `entrypoint(ctx)`, before `session.start()`:**
   - Call `setup_langfuse(metadata={"langfuse.session.id": ctx.room.name})`. Langfuse groups all spans with the same session ID into one session. The metadata is optional.
   - Register a shutdown callback that calls `provider.force_flush()` (`ctx.add_shutdown_callback(...)`). Without it, the last spans of a call can be lost when the job ends.
   - Optional, and not Langfuse-specific: add a `metrics_collected` handler that calls `metrics.log_metrics(ev.metrics)` to write latency and token use to the log.
5. **Check the result in Langfuse → Traces.**

## Metadata attributes

Pass these through `set_tracer_provider(..., metadata={...})`. They are added to every span:

| Attribute | Effect in Langfuse |
|---|---|
| `langfuse.session.id` | Groups traces into a session (one call) |
| `langfuse.user.id` | Lets you filter by user |
| `langfuse.trace.name` | Trace name in the list |
| `langfuse.trace.tags` | Tags for filtering |

## Optional parts of the guide

- **Langfuse SDK interop:** `@observe()`, `propagate_attributes(user_id=..., session_id=..., tags=[...], metadata={...}, version=...)` and `start_as_current_observation(...)` can trace your own code next to LiveKit's spans. Short-lived scripts must call `langfuse.flush()` at the end.
- **Troubleshooting:**
  - `LANGFUSE_DEBUG="True"` turns on SDK debug logging.
  - Spans in the logs but not in Langfuse: flush, then check the keys and base URL.
  - No spans at all: the tracer must be set up before the agent code runs.
  - Every span counts as billable usage, so filter out spans you don't need.
- **Next steps** (not set up here): prompt management, scores and evaluations, LLM-as-a-judge, datasets, dashboards.

## How this project does it

[`src/webxpay_agent/tracing.py`](../src/webxpay_agent/tracing.py) follows the guide but does not use the `langfuse` package. It sends spans straight to Langfuse's OpenTelemetry endpoint:

- `OTLPSpanExporter` → `{LANGFUSE_BASE_URL}/api/public/otel/v1/traces`, with `Authorization: Basic base64(public_key:secret_key)`, through a `BatchSpanProcessor`. All spans are sent, which matches `should_export_span=lambda span: True`.
- Metadata: `langfuse.session.id` = the SIP call ID (the guide uses the room name), plus `langfuse.trace.name` = `AI_AGENT_NAME`.
- If any `LANGFUSE_*` key is empty, tracing is switched off and nothing is raised, so local runs work without Langfuse.
- Called in `entrypoint()` before `session.start()` ([`main.py`](../src/webxpay_agent/main.py)). `force_flush()` runs in the shutdown callback after the call record is posted.
- `LANGFUSE_DEBUG` has no effect here, because the Langfuse SDK is not used.

Not done yet (optional):
- `langfuse.user.id` (the caller's number). It would send phone numbers to Langfuse, so check that this is allowed first.
- Tags or a version.
- The `metrics_collected` log handler.
